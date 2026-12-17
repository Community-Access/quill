"""Who is speaking in a WebVTT or SubRip cue (pure, wx-free, strict-typed).

Publishers name speakers in two ways, and until 2026-12 Cast threw both away
(transcription plan, section 11 item 2):

* **WebVTT voice spans**, ``<v Dana Lee>Welcome back.</v>`` (also with a class,
  ``<v.host Dana Lee>``). This is the convention the podcast namespace and the
  big podcast directories use, so it is where most published speaker names are.
  It is unambiguous, and always believed.
* **A ``Name:`` label** at the start of a cue, the SubRip habit. This one is
  ambiguous -- "Note: the episode was recorded in March" has the same shape --
  so :func:`apply_labels` is deliberately conservative; see there.

**A cue with more than one voice.** A cue's ``speaker`` is the first voice that
says something in it. A later voice in the same cue keeps its name *in the text*
(``Hi. Bob: Hello.``), so nobody's words are silently given to somebody else,
and the timing is never invented by splitting one cue into two.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

#: An opening voice span (``<v Name>``, ``<v.class Name>``) or a closing one.
_VOICE_RE = re.compile(r"<v(?:\.[^\s>]*)?(?:[ \t]+([^>]*))?>|</v\s*>")
#: Every other piece of inline markup: ``<i>``, ``<c.yellow>``, the per-word
#: timestamps some captioners write (``<00:00:01.240>``).
_TAG_RE = re.compile(r"<[^>]*>")
_ENTITIES = {"&amp;": "&", "&lt;": "<", "&gt;": ">", "&nbsp;": " ", "&lrm;": "", "&rlm;": ""}
_ENTITY_RE = re.compile("|".join(re.escape(name) for name in _ENTITIES))

#: The longest label believed to be a name, in words and in characters.
_MAX_LABEL_WORDS = 4
_MAX_LABEL_CHARS = 40
_LABEL_RE = re.compile(rf"^([^\s:][^:]{{0,{_MAX_LABEL_CHARS - 1}}}?):\s+(?=\S)")

#: Words that start ordinary sentences with a colon. A label holding any of them
#: is never a speaker: missing a rare speaker leaves the name in the text, as it
#: always was, while believing "Note" would invent a person.
_NOT_NAMES = frozenset(
    """
    note notes nb ps pps warning caution update updated edit edited example correction
    corrections disclaimer tip tips hint important reminder source sources credit
    credits transcript translation music sound chapter part step question answer
    summary subject title topic link links website web email phone time date location
    sponsor sponsors ad ads advertisement fact facts bonus spoiler spoilers quote rule
    rules lesson key takeaway takeaways breaking fun pro con pros cons so well now look
    listen yes no okay ok first second third finally today tonight tomorrow yesterday
    also but and or remember basically meanwhile again plus result results reason
    problem solution verdict bottom line news alert episode season show intro outro
    recap previously next coming up live here there this that what why how who when
    where which content trigger
    """.split()
)


def plain_text(fragment: str) -> str:
    """*fragment* with every tag dropped, entities decoded and spaces collapsed."""
    text = _TAG_RE.sub("", fragment)
    text = _ENTITY_RE.sub(lambda match: _ENTITIES[match.group(0)], text)
    return " ".join(text.split())


def split_voices(body: str) -> tuple[str, str]:
    """One cue's raw body as ``(speaker, text)``; ``speaker`` is "" without a voice span."""
    pieces: list[tuple[str, str]] = []
    speaker = ""
    position = 0
    for match in _VOICE_RE.finditer(body):
        pieces.append((speaker, body[position : match.start()]))
        speaker = plain_text(match.group(1) or "") if match.group(0)[1] == "v" else ""
        position = match.end()
    pieces.append((speaker, body[position:]))
    spoken = [(who, plain_text(words)) for who, words in pieces]
    spoken = [(who, words) for who, words in spoken if words]
    first = next((who for who, _words in spoken if who), "")
    parts = [f"{who}: {words}" if who and who != first else words for who, words in spoken]
    return first, " ".join(parts)


def cue_line_text(body: str) -> str:
    """A cue's raw body as one plain line, a voice span written ``Name: text``."""
    speaker, text = split_voices(body)
    return f"{speaker}: {text}" if speaker and text else text


def label_of(text: str) -> tuple[str, str] | None:
    """``(name, rest)`` when *text* opens with something shaped like a speaker label.

    The shape: one to four words, each starting with a capital (or a letter with
    no case, so names in scripts without capitals still count; a later word may
    also be a number, for "Speaker 2"), at most 40 characters, then a colon and
    a space and more words. Single letters ("Q:", "A:") and any label holding a
    word from :data:`_NOT_NAMES` are refused.
    """
    match = _LABEL_RE.match(text)
    if match is None:
        return None
    name = match.group(1).strip()
    words = name.split()
    if len(name) < 2 or not 1 <= len(words) <= _MAX_LABEL_WORDS:
        return None
    if not all(_name_word(word, first=index == 0) for index, word in enumerate(words)):
        return None
    if any(word.strip(".'’-").casefold() in _NOT_NAMES for word in words):
        return None
    return name, text[match.end() :].strip()


def _name_word(word: str, *, first: bool) -> bool:
    if not first and word.isdigit():
        return True
    if not word[0].isalpha() or word[0].islower():
        return False
    return all(ch.isalnum() or ch in ".'’-" for ch in word)


def apply_labels(cues: Sequence[tuple[str, str]]) -> list[tuple[str, str]]:
    """``(speaker, text)`` for every cue, reading ``Name:`` labels where they are labels.

    *cues* is each cue's ``(voice speaker, text)``, in order. Three rules keep an
    ordinary sentence from becoming a person:

    1. Only a cue without a voice span is read for a label; a voice span wins.
    2. A label must have :func:`label_of`'s shape.
    3. A label on the first cue can introduce a single speaker. Otherwise two
       distinct labels must appear before they are treated as speaker changes.

    Where labels are believed, a cue with neither a label nor a voice keeps the
    speaker before it, because the SubRip habit (and :func:`cues_to_srt`) names
    the speaker only when the speaker changes.
    """
    labels = [None if who else label_of(text) for who, text in cues]
    if not labels or (
        labels[0] is None and len({label[0].casefold() for label in labels if label}) < 2
    ):
        return list(cues)
    result: list[tuple[str, str]] = []
    current = ""
    for (who, text), label in zip(cues, labels, strict=True):
        if who:
            current = who
            result.append((who, text))
        elif label is not None:
            current = label[0]
            result.append(label)
        else:
            result.append((current, text))
    return result


def escape(text: str) -> str:
    """*text* safe inside a WebVTT cue: ``&``, ``<`` and ``>`` as entities."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
