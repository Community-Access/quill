"""Chapter Workbench: background jobs that land after the window was left."""

from __future__ import annotations

from types import SimpleNamespace

from quill.core.speech.chapters import Chapter
from quill.ui.audio_studio.chapter_workbench_silence import SilenceProposalMixin


def _chapter(index: int, start: int, end: int, title: str) -> Chapter:
    return Chapter(index=index, title=title, start_ms=start, end_ms=end)


class _Host(SilenceProposalMixin):
    def __init__(self, chapters: list[Chapter]) -> None:
        self._book = SimpleNamespace(chapters=chapters, total_ms=100_000)
        self.said: list[str] = []
        self.applied: list[list[Chapter]] = []
        self.alive = True

    def __bool__(self) -> bool:
        return self.alive

    def _announce(self, text: str) -> None:
        self.said.append(text)

    def _apply(self, chapters: list[Chapter], *, select: int, spoken: str) -> None:
        self.applied.append(chapters)


def test_a_completion_after_the_window_closed_does_nothing() -> None:
    host = _Host([])
    calls: list[str] = []
    guarded = host._live(lambda r: calls.append(r))
    guarded("a")
    host.alive = False
    guarded("b")
    host._place_kept = True
    host.alive = True
    guarded("c")  # left through Close and Discard: the place was kept
    assert calls == ["a"]


def test_keep_mine_merges_against_the_chapters_as_they_are_when_the_scan_lands() -> None:
    before = [_chapter(1, 0, 100_000, "Whole book")]
    host = _Host(before)
    # While the scan ran the listener split the book and renamed a chapter.
    host._book.chapters = [
        _chapter(1, 0, 50_000, "My first"),
        _chapter(2, 50_000, 100_000, "My second"),
    ]
    proposal = [_chapter(1, 0, 20_000, "P"), _chapter(2, 70_000, 100_000, "P")]
    host._land_proposal(proposal, before, "keep")
    titles = [c.title for c in host.applied[0]]
    assert "My first" in titles and "My second" in titles
