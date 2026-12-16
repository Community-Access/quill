"""Player's local chapter draft. All boundary math uses the Studio edit functions."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

from quill.core.media.player_edits import Revision
from quill.core.speech.chapters import Chapter, add_chapter, delete_chapter, nudge_chapter_start


def time_words(ms: int) -> str:
    minutes, rest = divmod(max(0, ms), 60000)
    hours, minutes = divmod(minutes, 60)
    parts = []
    if hours:
        parts.append(f"{hours} hour{'s' if hours != 1 else ''}")
    if minutes:
        parts.append(f"{minutes} minute{'s' if minutes != 1 else ''}")
    if rest or not parts:
        seconds = f"{rest / 1000:.3f}".rstrip("0").rstrip(".")
        parts.append(f"{seconds} second{'s' if rest != 1000 else ''}")
    return " ".join(parts)


def title_text(value: str) -> str:
    text = value.strip()
    if not text or not text.isprintable() or len(text) > 300:
        raise ValueError("Use a single line of up to 300 characters for the chapter name.")
    return text


@dataclass(frozen=True, slots=True)
class Edit:
    rows: tuple[Chapter, ...]
    focus: int
    action: str


@dataclass(slots=True)
class ChapterDraft:
    path: Path
    original: Revision
    duration: int
    rows: tuple[Chapter, ...]
    cue_original: Revision | None = None
    saved: tuple[Chapter, ...] = field(init=False)
    focus: int = 0
    past: list[Edit] = field(default_factory=list)
    future: list[Edit] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.saved = self.rows
        if self.duration <= 0:
            raise ValueError("Wait for the length of this recording before editing chapters.")

    @property
    def changed(self) -> bool:
        return self.saved != self.rows

    def selected(self) -> Chapter:
        if not 0 <= self.focus < len(self.rows):
            raise ValueError("Choose a chapter first.")
        return self.rows[self.focus]

    def apply(self, rows: list[Chapter], focus: int, action: str) -> None:
        if tuple(rows) == self.rows:
            return
        self.past.append(Edit(self.rows, self.focus, action))
        del self.past[:-100]
        self.future.clear()
        self.rows = tuple(rows)
        self.focus = max(0, min(focus, len(rows) - 1))

    def history(self, *, redo: bool = False) -> str:
        source, target = (self.future, self.past) if redo else (self.past, self.future)
        if not source:
            return "Nothing to redo." if redo else "Nothing to undo."
        previous = source.pop()
        target.append(Edit(self.rows, self.focus, previous.action))
        self.rows, self.focus = previous.rows, previous.focus
        return ("Redid " if redo else "Undid ") + previous.action + "."

    def insert(self, ms: int) -> str:
        if not 0 <= ms < self.duration:
            raise ValueError("Move inside the recording to add a chapter.")
        rows = list(self.rows)
        if not rows:
            rows = [Chapter(0, "Chapter 1", 0, self.duration)]
        if self.rows or ms:
            index = sum(1 for marker in rows if marker.start_ms < ms)
            rows = add_chapter(rows, ms, title=f"Chapter {index + 1}", min_part_ms=250)
        else:
            index = 0
        name = rows[index].title
        self.apply(rows, index, f"adding {name}")
        return f"{name} added at {time_words(ms)}."

    def rename(self, title: str) -> str:
        old = self.selected()
        name = title_text(title)
        rows = list(self.rows)
        rows[self.focus] = replace(old, title=name)
        self.apply(rows, self.focus, f"renaming {old.title} to {name}")
        return f"Chapter named {name}."

    def remove(self) -> str:
        name = self.selected().title
        rows = delete_chapter(list(self.rows), self.focus) if len(self.rows) > 1 else []
        self.apply(rows, self.focus, f"removing {name}")
        return f"Removed {name}."

    def retime(self, delta: int) -> str:
        name = self.selected().title
        rows, actual = nudge_chapter_start(list(self.rows), self.focus, delta, min_part_ms=250)
        if not actual:
            return "At the next chapter boundary."
        self.apply(rows, self.focus, f"moving {name}")
        return time_words(self.selected().start_ms)


def proposed(path: Path, duration: int, transcript: Path | None = None) -> list[Chapter]:
    """Only local transcript text or the existing local FFmpeg silence scan."""
    if transcript is None:
        from quill.core.speech.silence import detect_silence_chapters

        times = [(row.start_ms, row.title) for row in detect_silence_chapters(path)]
    else:
        from quill.core.podcasts.chapter_inference import parse_timed_cues, segment_transcript

        if transcript.stat().st_size > 16 * 1024 * 1024:
            raise ValueError("Choose a timed transcript under 16 MB.")
        cues = parse_timed_cues(transcript.read_text(encoding="utf-8-sig"))
        times = [(row.start_ms, row.title) for row in segment_transcript(cues, total_ms=duration)]
    pairs = sorted(
        {int(start): title_text(title) for start, title in times if 0 <= start < duration}.items()
    )
    if len(pairs) < 2:
        return []
    if pairs[0][0]:
        pairs.insert(0, (0, "Chapter 1"))
    return [
        Chapter(i, title, start, pairs[i + 1][0] if i + 1 < len(pairs) else duration)
        for i, (start, title) in enumerate(pairs)
    ]
