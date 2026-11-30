"""Chapter report and Podcasting 2.0 sidecar files written beside an audiobook.

Split from ``audiobook.py`` (GATE-11); both names are still importable from there.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from quill.core.storage import write_text_atomic

if TYPE_CHECKING:
    from quill.core.speech.audiobook import AudiobookChapter

__all__ = ["chapter_report_text", "write_book_sidecars"]


def chapter_report_text(chapters: list[AudiobookChapter], *, title: str = "") -> str:
    """A plain-text chapter report (one readable line per chapter) for the output folder."""
    from quill.core.speech.chapter_io import format_timestamp
    from quill.core.speech.chapters import ChapterSection, compute_chapters

    computed = compute_chapters([
        ChapterSection(title=c.title, duration_ms=c.duration_ms) for c in chapters
    ])
    lines = [f"Chapter report{': ' + title if title else ''}", ""]
    for c in computed:
        lines.append(
            f"{c.index + 1:3d}. {c.title} — starts {format_timestamp(c.start_ms)}, "
            f"runs {format_timestamp(c.duration_ms)}"
        )
    total = computed[-1].end_ms if computed else 0
    lines.extend(["", f"{len(computed)} chapter(s), {format_timestamp(total)} total."])
    return "\n".join(lines) + "\n"


def write_book_sidecars(
    output_path: Path, chapters: list[AudiobookChapter], *, title: str = ""
) -> list[Path]:
    """Write the chapter report and Podcasting 2.0 ``…chapters.json`` next to the book.

    Best-effort artifacts for the completion story: the report is a plain-text
    listing anyone can read, the sidecar is the podcast-namespace chapters file
    players and hosts consume. Returns the paths written.
    """
    from quill.core.speech.chapter_io import chapters_to_pod2
    from quill.core.speech.chapters import ChapterSection, compute_chapters

    computed = compute_chapters([
        ChapterSection(title=c.title, duration_ms=c.duration_ms) for c in chapters
    ])
    report_path = output_path.with_suffix(".chapters.txt")
    write_text_atomic(report_path, chapter_report_text(chapters, title=title))
    sidecar_path = output_path.with_suffix(".chapters.json")
    write_text_atomic(sidecar_path, chapters_to_pod2(computed))
    return [report_path, sidecar_path]
