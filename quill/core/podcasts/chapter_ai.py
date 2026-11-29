"""What the Chapter List asks the AI, and what it keeps (Podcast PR 7).

Three verbs, all from a chapter's **transcript** and never its audio:

* **Summarise** one chapter, several, or the whole episode, as a headed outline
  (one ``Title, 12:34`` header per chapter, then a short paragraph).
* **Ask** about one chapter; the answer is built only from that chapter's words,
  quotes times as ``[12:34]``, and :func:`times_in_answer` turns those into
  places the window can jump to.
* **Suggest titles** for chapters called "Untitled". They are suggestions: the
  list says so every time and never writes one into the episode.

Results are cached per episode and per chapter, so asking twice sends nothing.
Pure and wx-free; the send itself goes through Cast's shared AI service.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from quill.core.podcasts.chapter_list import ChapterRow
from quill.core.podcasts.transcripts import TranscriptCue

__all__ = [
    "SUMMARY_LENGTHS",
    "ChapterText",
    "TitleSuggestion",
    "chapter_texts",
    "load_cached",
    "parse_suggestions",
    "question_prompt",
    "save_cached",
    "summary_key",
    "summary_prompt",
    "times_in_answer",
    "titles_prompt",
    "untitled_rows",
]

#: Sentences per chapter for each summary length setting.
SUMMARY_LENGTHS = {"short": "one or two sentences", "medium": "three or four sentences"}
_PER_CHAPTER_CHARS = 6000
_TIME = re.compile(r"\[(?:(\d{1,2}):)?(\d{1,2}):(\d{2})\]")
_SPACE = re.compile(r"\s+")


@dataclass(frozen=True, slots=True)
class ChapterText:
    """One chapter with the words spoken in it."""

    row: ChapterRow
    text: str


@dataclass(frozen=True, slots=True)
class TitleSuggestion:
    index: int
    old: str
    new: str

    def spoken(self) -> str:
        return f"Chapter {self.index + 1}, suggested title: {self.new}"


def _stamp(ms: int) -> str:
    seconds = max(0, ms) // 1000
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def chapter_texts(
    rows: Sequence[ChapterRow], cues: Sequence[TranscriptCue], *, stamps: bool = False
) -> list[ChapterText]:
    """Each chapter's words; a cue belongs to the chapter it starts in.

    With *stamps* each cue is prefixed ``[M:SS]`` so an answer can point at times.
    """
    out: list[ChapterText] = []
    for row in rows:
        last = row.end_ms if row.end_ms > row.start_ms else None
        parts = [
            (f"[{_stamp(c.start_ms)}] " if stamps else "") + c.text.strip()
            for c in cues
            if c.start_ms >= row.start_ms and (last is None or c.start_ms < last) and c.text.strip()
        ]
        out.append(ChapterText(row, _SPACE.sub(" ", " ".join(parts)).strip()))
    return out


def untitled_rows(rows: Sequence[ChapterRow]) -> list[ChapterRow]:
    return [r for r in rows if not r.title.strip() or r.title.strip().lower() == "untitled"]


# -- prompts --------------------------------------------------------------------


def summary_prompt(
    podcast: str, episode: str, chapters: Sequence[ChapterText], *, length: str = "short"
) -> str:
    """A headed outline: a ``Title, M:SS`` header and a short paragraph per chapter."""
    size = SUMMARY_LENGTHS.get(length, SUMMARY_LENGTHS["short"])
    lines = [
        f"Summarise these chapters of the podcast {podcast!r}, episode {episode!r}, "
        "using only the words below. For each chapter write a header line exactly as "
        f"given, then {size} on what is said. Do not add topics that are not there. "
        "Answer in plain sentences with no tables or diagrams.",
        "",
    ]
    for item in chapters:
        lines.append(f"{header(item.row)}")
        lines.append(item.text[:_PER_CHAPTER_CHARS] or "(nothing transcribed)")
        lines.append("")
    return "\n".join(lines)


def header(row: ChapterRow) -> str:
    """The house form: title first, then the time."""
    return f"{row.title.strip() or 'Untitled'}, {_stamp(row.start_ms)}"


def question_prompt(question: str, item: ChapterText) -> str:
    """Ask about one chapter; the answer may use only its words and cites ``[M:SS]``."""
    return (
        f"Answer the question using only the transcript of the chapter "
        f"{header(item.row)!r} below. If the transcript does not say, say that it "
        "does not. When you refer to something said, give its time in square brackets "
        "exactly as it appears, like [12:34]. Answer in plain sentences.\n\n"
        f"Question: {question.strip()}\n\nTranscript:\n{item.text[: _PER_CHAPTER_CHARS * 2]}"
    )


def titles_prompt(chapters: Sequence[ChapterText]) -> str:
    lines = [
        "Give each podcast chapter below a short, specific title of at most eight "
        "words, from what is said in it. Do not invent topics that are not there.",
        "",
    ]
    for number, item in enumerate(chapters, start=1):
        lines.append(f"Chapter {number} (now titled {item.row.title!r}):")
        lines.append(item.text[:1500] or "(nothing transcribed)")
        lines.append("")
    lines.append('Answer with JSON only: {"titles": [{"chapter": 1, "title": "..."}]}')
    return "\n".join(lines)


def parse_suggestions(answer: str, chapters: Sequence[ChapterText]) -> list[TitleSuggestion]:
    """The suggestions in a model's JSON answer; anything malformed is dropped."""
    match = re.search(r"\{.*\}|\[.*\]", answer, re.DOTALL)
    if match is None:
        return []
    try:
        data = json.loads(match.group(0))
    except ValueError:
        return []
    entries = data.get("titles") if isinstance(data, dict) else data
    found: list[TitleSuggestion] = []
    seen: set[int] = set()
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict):
            continue
        try:
            position = int(str(entry.get("chapter"))) - 1
        except ValueError:
            continue
        title = _SPACE.sub(" ", str(entry.get("title", ""))).strip()[:80]
        if not 0 <= position < len(chapters) or position in seen or not title:
            continue
        seen.add(position)
        row = chapters[position].row
        found.append(TitleSuggestion(row.index, row.title, title))
    return found


def times_in_answer(answer: str) -> list[int]:
    """The ``[M:SS]`` or ``[H:MM:SS]`` times an answer cites, in order, as milliseconds."""
    seen: list[int] = []
    for hours, minutes, seconds in _TIME.findall(answer):
        ms = ((int(hours or 0) * 60 + int(minutes)) * 60 + int(seconds)) * 1000
        if ms not in seen:
            seen.append(ms)
    return seen


# -- cache ----------------------------------------------------------------------


def summary_key(kind: str, rows: Sequence[ChapterRow], extra: str = "") -> str:
    """A key naming what was asked: the kind, the chapters and any question."""
    span = ",".join(f"{r.start_ms}-{r.end_ms}" for r in rows)
    return hashlib.sha256(f"{kind}|{span}|{extra}".encode()).hexdigest()[:24]


def _path(show_id: str, guid: str) -> Path:
    from quill.core.paths import app_data_dir

    name = hashlib.sha256(f"{show_id}\n{guid}".encode()).hexdigest()[:32]
    return app_data_dir() / "podcast-chapter-ai" / f"{name}.json"


def load_cached(show_id: str, guid: str, key: str) -> str:
    try:
        data = json.loads(_path(show_id, guid).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    value = data.get(key) if isinstance(data, dict) else None
    return value if isinstance(value, str) else ""


def save_cached(show_id: str, guid: str, key: str, text: str) -> None:
    from quill.core.storage import write_text_atomic

    path = _path(show_id, guid)
    try:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        if not isinstance(data, dict):
            data = {}
        data[key] = text
        path.parent.mkdir(parents=True, exist_ok=True)
        write_text_atomic(path, json.dumps(data, ensure_ascii=False))
    except OSError:
        return
