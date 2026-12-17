"""Gemini Transcribe 1's words: read, shifted, stitched, matched and grouped.

The pure half of :mod:`quill.core.speech.gemini_transcribe`. Nothing here
touches the network, the disk or wx; every function takes data and returns
data, so the hard parts of the transcription -- where one piece's words stop
and the next piece's begin, who is speaking across a seam, and how words
become readable lines -- are all tested without a key.

**What Google returns.** An interaction's ``steps`` hold a ``model_output``
step whose ``content`` is a ``text`` item: the transcript as one string, and
``annotations`` of type ``word_info``, one per word, with ``start_offset`` and
``end_offset`` as durations (``"1.250s"``), the ``speaker`` (``"spk:0"``) when
speakers were asked for, and ``start_index`` / ``end_index`` into the text.
**Those indexes count UTF-8 bytes, not characters**
(https://aistudio.google.com/docs/transcribe), so a transcript with one "é" in
it would slice every later word one character late if they were used as
Python string positions. :func:`utf8_char_table` converts them.

**Stitching.** With speakers on, a recording is sent in pieces of 14 minutes or
less that overlap by about five seconds around a silence (the *seam*). Each
piece's words are shifted by the piece's start, and a word is kept from the
piece on whose side of the seam its middle falls, so the overlap is heard once.

**Speakers across pieces.** Gemini numbers speakers afresh in every piece:
``spk:0`` in piece two need not be ``spk:0`` in piece one. A
:data:`SpeakerMatcher` takes one seam's evidence and maps the new piece's
labels to the speakers already known. :func:`match_by_words` does it by word
identity in the overlap -- the same words at the same moments in both pieces
were said by the same person. It is deliberately the seam where voice matching
plugs in: a later step can pass a matcher that compares voice embeddings from
the local speaker model over ``SeamEvidence.audio_path``, and nothing else here
changes. A speaker the matcher cannot place becomes a new speaker.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from quill.core.podcasts.transcripts import TranscriptCue

__all__ = [
    "GeminiWord",
    "SeamEvidence",
    "SpeakerMatcher",
    "group_into_cues",
    "match_by_words",
    "parse_offset_ms",
    "shift_words",
    "stitch_pieces",
    "utf8_char_index",
    "utf8_char_table",
    "words_from_interaction",
]

#: A pause at least this long between two words starts a new line.
PAUSE_MS = 700
#: A line is closed at a sentence end once it has at least this many words.
MIN_SENTENCE_WORDS = 3
#: No line runs longer than this, or has more characters than this; it is cut
#: at the next word.
MAX_CUE_MS = 15_000
MAX_CUE_CHARS = 180
#: Two words in the overlap are "the same word" when their starts are this close.
SAME_WORD_MS = 600

_SENTENCE_END = (".", "?", "!", "…", "。", "？", "！")
_WORD_CHARS = re.compile(r"[\W_]+", re.UNICODE)


@dataclass(frozen=True, slots=True)
class GeminiWord:
    """One timed word.

    ``display`` is the word as it reads in the transcript, with the punctuation
    and spacing that follow it, so a line is rebuilt by joining displays rather
    than by guessing where spaces go (which would be wrong for Chinese or
    Japanese). ``speaker`` is Google's label inside one piece until
    :func:`stitch_pieces` replaces it with a recording-wide one.
    """

    start_ms: int
    end_ms: int
    text: str
    display: str
    speaker: str = ""
    language: str = ""

    @property
    def middle_ms(self) -> int:
        return (self.start_ms + self.end_ms) // 2


@dataclass(frozen=True, slots=True)
class SeamEvidence:
    """What a :data:`SpeakerMatcher` sees at one seam between two pieces.

    ``before`` are the earlier piece's words in the overlap, already carrying
    recording-wide speaker names; ``after`` are the new piece's words in the
    overlap, carrying the new piece's own labels. ``audio_path`` is the decoded
    recording (16 kHz mono WAV) when there is one, for a voice matcher to cut
    the overlap from; the word matcher ignores it.
    """

    start_ms: int
    end_ms: int
    before: tuple[GeminiWord, ...]
    after: tuple[GeminiWord, ...]
    known_speakers: tuple[str, ...]
    new_labels: tuple[str, ...]
    audio_path: Path | None = None


#: Maps a new piece's labels to recording-wide speakers already known. A label
#: left out of the answer becomes a new speaker.
SpeakerMatcher = Callable[[SeamEvidence], Mapping[str, str]]


# -- Reading Google's answer --------------------------------------------------


def parse_offset_ms(value: Any) -> int:
    """A Google duration (``"1.250s"``, ``1.25``, or ``{"seconds", "nanos"}``) in ms."""
    if value is None:
        return 0
    if isinstance(value, bool):
        return 0
    if isinstance(value, (int, float)):
        return max(0, int(round(float(value) * 1000)))
    if isinstance(value, Mapping):
        seconds = float(value.get("seconds", 0) or 0)
        nanos = float(value.get("nanos", 0) or 0)
        return max(0, int(round(seconds * 1000 + nanos / 1_000_000)))
    text = str(value).strip().lower()
    if text.endswith("ms"):
        try:
            return max(0, int(round(float(text[:-2]))))
        except ValueError:
            return 0
    if text.endswith("s"):
        text = text[:-1]
    try:
        return max(0, int(round(float(text) * 1000)))
    except ValueError:
        return 0


def utf8_char_table(text: str) -> list[int]:
    """For every UTF-8 byte position in *text*, the character position there.

    ``table[b]`` is the number of whole characters that end at or before byte
    *b*; the table has ``len(text.encode()) + 1`` entries. Built once per
    transcript, so converting every word is linear rather than quadratic.
    """
    table: list[int] = []
    for index, char in enumerate(text):
        table.extend([index] * len(char.encode("utf-8")))
    table.append(len(text))
    return table


def utf8_char_index(table: Sequence[int], byte_offset: int, *, round_up: bool = False) -> int:
    """The character position for *byte_offset*, clamped to the text.

    An offset that lands inside a multi-byte character (which Google should
    never send) rounds down for a start and up for an end, so a word never
    loses half a character.
    """
    if not table:
        return 0
    last = len(table) - 1
    offset = min(max(0, int(byte_offset)), last)
    char = table[offset]
    if round_up and offset > 0 and table[offset - 1] == char and offset != last:
        # Inside a character: the end belongs after it.
        return char + 1
    return char


def _text_items(payload: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """Every ``text`` content item of the model's output, in order."""
    items: list[Mapping[str, Any]] = []
    steps = payload.get("steps")
    if isinstance(steps, list):
        for step in steps:
            if not isinstance(step, Mapping) or step.get("type") not in (
                "model_output",
                None,
            ):
                continue
            content = step.get("content")
            if isinstance(content, Mapping):
                content = [content]
            if isinstance(content, list):
                items.extend(
                    part
                    for part in content
                    if isinstance(part, Mapping) and part.get("type", "text") == "text"
                )
    outputs = payload.get("outputs")
    if not items and isinstance(outputs, list):
        items.extend(
            part
            for part in outputs
            if isinstance(part, Mapping) and part.get("type", "text") == "text"
        )
    return items


def _words_of_item(item: Mapping[str, Any]) -> tuple[str, list[GeminiWord]]:
    text = str(item.get("text") or "")
    annotations = item.get("annotations")
    infos = [
        a
        for a in (annotations if isinstance(annotations, list) else [])
        if isinstance(a, Mapping) and a.get("type", "word_info") == "word_info"
    ]
    table = utf8_char_table(text)
    spans: list[tuple[int, int] | None] = []
    for info in infos:
        if "start_index" in info and "end_index" in info:
            try:
                start = utf8_char_index(table, int(info["start_index"]))
                end = utf8_char_index(table, int(info["end_index"]), round_up=True)
            except (TypeError, ValueError):
                spans.append(None)
                continue
            spans.append((start, max(start, end)))
        else:
            spans.append(None)
    words: list[GeminiWord] = []
    for position, info in enumerate(infos):
        span = spans[position]
        spoken = str(info.get("text") or "")
        if span is not None:
            start_char, end_char = span
            if not spoken:
                spoken = text[start_char:end_char]
            following = next((s for s in spans[position + 1 :] if s is not None), None)
            display = text[start_char : following[0] if following else len(text)]
        else:
            display = spoken + " "
        if not spoken.strip() and not display.strip():
            continue
        words.append(
            GeminiWord(
                start_ms=parse_offset_ms(info.get("start_offset")),
                end_ms=parse_offset_ms(info.get("end_offset")),
                text=spoken.strip(),
                display=display,
                speaker=str(info.get("speaker") or ""),
                language=str(info.get("language_code") or ""),
            )
        )
    return text, words


def words_from_interaction(
    payload: Mapping[str, Any], *, duration_ms: int = 0
) -> tuple[str, list[GeminiWord]]:
    """The transcript text and its timed words from one finished interaction.

    A transcript that came back without word timings (which word timestamps
    should prevent) is kept as one word spanning *duration_ms*, so text is
    never dropped for want of times.
    """
    texts: list[str] = []
    words: list[GeminiWord] = []
    for item in _text_items(payload):
        text, item_words = _words_of_item(item)
        if text.strip():
            texts.append(text.strip())
        if item_words:
            words.extend(item_words)
        elif text.strip():
            words.append(GeminiWord(0, max(0, duration_ms), text.strip(), text.strip() + " "))
    words.sort(key=lambda w: (w.start_ms, w.end_ms))
    return "\n".join(texts), words


# -- Pieces back into one recording -------------------------------------------


def shift_words(words: Iterable[GeminiWord], offset_ms: int) -> list[GeminiWord]:
    """*words* moved later by *offset_ms*: a piece's times into the recording's."""
    return [replace(w, start_ms=w.start_ms + offset_ms, end_ms=w.end_ms + offset_ms) for w in words]


def _norm(text: str) -> str:
    return _WORD_CHARS.sub("", text).casefold()


def match_by_words(evidence: SeamEvidence) -> dict[str, str]:
    """Map the new piece's labels by the words both pieces heard in the overlap.

    Each new-piece word is paired with an unpaired earlier-piece word of the
    same spelling (case and punctuation ignored) that starts within
    :data:`SAME_WORD_MS`; every pair is a vote that the new label is that
    known speaker. Labels then take the speaker with the most votes, one to
    one, strongest pairing first. This is word identity, not voice: a speaker
    who says nothing in the overlap is not matched here.
    """
    used: set[int] = set()
    votes: dict[tuple[str, str], int] = {}
    for word in evidence.after:
        if not word.speaker:
            continue
        key = _norm(word.text)
        if not key:
            continue
        best: int | None = None
        for index, earlier in enumerate(evidence.before):
            if index in used or not earlier.speaker or _norm(earlier.text) != key:
                continue
            gap = abs(earlier.start_ms - word.start_ms)
            if gap > SAME_WORD_MS:
                continue
            if best is None or gap < abs(evidence.before[best].start_ms - word.start_ms):
                best = index
        if best is not None:
            used.add(best)
            pair = (word.speaker, evidence.before[best].speaker)
            votes[pair] = votes.get(pair, 0) + 1
    mapping: dict[str, str] = {}
    taken: set[str] = set()
    for (label, speaker), _count in sorted(votes.items(), key=lambda kv: (-kv[1], kv[0])):
        if label in mapping or speaker in taken:
            continue
        mapping[label] = speaker
        taken.add(speaker)
    return mapping


def _speaker_name(number: int) -> str:
    return f"Speaker {number}"


def stitch_pieces(
    pieces: Sequence[tuple[int, int, int, int, Sequence[GeminiWord]]],
    *,
    speakers: bool,
    matcher: SpeakerMatcher | None = None,
    audio_path: Path | None = None,
) -> list[GeminiWord]:
    """One recording's words from its pieces' words.

    Each piece is ``(start_ms, end_ms, keep_from_ms, keep_until_ms, words)``
    with *words* already shifted into recording time. A word is kept from the
    piece whose ``[keep_from_ms, keep_until_ms)`` holds its middle. With
    *speakers*, labels become ``Speaker 1``, ``Speaker 2`` ... in order of
    first appearance, matched across seams by *matcher* (default
    :func:`match_by_words`); without, the speaker is cleared.
    """
    match = matcher or match_by_words
    result: list[GeminiWord] = []
    known: list[str] = []
    previous_all: list[GeminiWord] = []  # the previous piece, in recording names
    for number, (start_ms, _end_ms, keep_from, keep_until, words) in enumerate(pieces):
        names: dict[str, str] = {}
        if speakers and number > 0:
            labels = tuple(sorted({w.speaker for w in words if w.speaker}))
            prev_end = pieces[number - 1][1]
            evidence = SeamEvidence(
                start_ms=start_ms,
                end_ms=prev_end,
                before=tuple(w for w in previous_all if start_ms <= w.middle_ms < prev_end),
                after=tuple(w for w in words if start_ms <= w.middle_ms < prev_end),
                known_speakers=tuple(known),
                new_labels=labels,
                audio_path=audio_path,
            )
            proposed = match(evidence)
            claimed: set[str] = set()
            for label, speaker in proposed.items():
                if label in labels and speaker in known and speaker not in claimed:
                    names[label] = speaker
                    claimed.add(speaker)
        renamed: list[GeminiWord] = []
        for word in words:
            if not speakers:
                renamed.append(replace(word, speaker=""))
                continue
            label = word.speaker or "?"
            if label not in names:
                names[label] = _speaker_name(len(known) + 1)
                known.append(names[label])
            renamed.append(replace(word, speaker=names[label]))
        previous_all = renamed
        for word in renamed:
            if keep_from <= word.middle_ms < keep_until or (
                number == len(pieces) - 1 and word.middle_ms >= keep_until
            ):
                if result and _duplicate(result[-1], word):
                    continue
                result.append(word)
    # Speakers who were named but never kept a word (all theirs fell in an
    # overlap) leave gaps in the numbering; renumber in order of appearance.
    if speakers:
        order: dict[str, str] = {}
        for word in result:
            if word.speaker not in order:
                order[word.speaker] = _speaker_name(len(order) + 1)
        result = [replace(w, speaker=order[w.speaker]) for w in result]
    return result


def _duplicate(earlier: GeminiWord, word: GeminiWord) -> bool:
    """The same word heard twice across a seam (timings a hair apart)."""
    return (
        abs(earlier.start_ms - word.start_ms) < 250
        and _norm(earlier.text) == _norm(word.text)
        and bool(_norm(word.text))
    )


# -- Words into lines ----------------------------------------------------------


def _cue(words: Sequence[GeminiWord]) -> TranscriptCue:
    text = " ".join("".join(w.display for w in words).split())
    return TranscriptCue(
        start_ms=words[0].start_ms,
        end_ms=max(w.end_ms for w in words),
        text=text,
        speaker=words[0].speaker,
    )


def group_into_cues(words: Sequence[GeminiWord]) -> list[TranscriptCue]:
    """Phrase-sized lines: a new line at a change of speaker, a pause, or a
    sentence end, and never longer than :data:`MAX_CUE_MS` or
    :data:`MAX_CUE_CHARS`."""
    cues: list[TranscriptCue] = []
    current: list[GeminiWord] = []
    chars = 0
    for word in words:
        if current:
            last = current[-1]
            ends_sentence = last.display.rstrip().endswith(_SENTENCE_END)
            if (
                word.speaker != last.speaker
                or word.start_ms - last.end_ms >= PAUSE_MS
                or (ends_sentence and len(current) >= MIN_SENTENCE_WORDS)
                or word.end_ms - current[0].start_ms > MAX_CUE_MS
                or chars + len(word.display) > MAX_CUE_CHARS
            ):
                cues.append(_cue(current))
                current, chars = [], 0
        current.append(word)
        chars += len(word.display)
    if current:
        cues.append(_cue(current))
    return [cue for cue in cues if cue.text]
