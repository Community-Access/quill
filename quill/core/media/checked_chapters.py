"""Session-local interval plans for checked chapters, independent of wx."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from time import monotonic
from typing import Literal, Protocol, Self

# The menu literals are audited separately; tests keep Cast, Player and the
# direct keyboard dispatch on the same chapter command.
CHECKED_CHAPTERS_KEY = "Ctrl+Alt+Shift+F5"


@dataclass(frozen=True)
class Interval:
    title: str
    start: int
    end: int


class ChapterTiming(Protocol):
    """The read-only timing fields shared by Cast and Player chapter records."""

    @property
    def title(self) -> str: ...

    @property
    def start_ms(self) -> int: ...

    @property
    def end_ms(self) -> int | None: ...


PlanAction = tuple[Literal["stop", "wait", "failed"], None] | tuple[Literal["seek"], int]


def intervals(chapters: Iterable[ChapterTiming], duration: int) -> tuple[Interval, ...]:
    """Use only ordered, non-overlapping, bounded, positive intervals."""
    rows = list(chapters)
    if duration <= 0 or not rows:
        raise ValueError("The chapter timing is not available.")
    result: list[Interval] = []
    for i, row in enumerate(rows):
        start = row.start_ms
        next_start = rows[i + 1].start_ms if i + 1 < len(rows) else duration
        end = row.end_ms if row.end_ms is not None else next_start
        if not (0 <= start < end <= next_start <= duration):
            raise ValueError("The chapter timing is not suitable for checked playback.")
        if result and start <= result[-1].start:
            raise ValueError("The chapter timing is not in playback order.")
        result.append(Interval(row.title, start, end))
    return tuple(result)


@dataclass
class Plan:
    """Only one owner's media; callers cancel on any explicit transport seek."""

    segments: tuple[Interval, ...]
    index: int = 0
    waiting_for: int | None = None
    seek_started: float = 0.0
    finish_current: bool = False

    @classmethod
    def build(
        cls,
        rows: Sequence[Interval],
        checks: Collection[int],
        position: int,
        *,
        finish_current: bool,
    ) -> Self:
        selected = tuple(row for i, row in enumerate(rows) if i in checks)
        current = next((row for row in rows if row.start <= position < row.end), None)
        if finish_current:
            selected = tuple(row for row in selected if row.start > position)
            if current is not None:
                selected = (current, *selected)
        return cls(selected, finish_current=finish_current)

    def begin(self, position: int) -> PlanAction:
        if not self.segments:
            return ("stop", None)
        first = self.segments[0]
        if self.finish_current and first.start <= position < first.end:
            return ("wait", None)
        self.waiting_for = first.start
        self.seek_started = monotonic()
        return ("seek", first.start)

    def paused(self) -> None:
        if self.waiting_for is not None:
            self.seek_started = monotonic()

    def tick(self, position: int) -> PlanAction:
        if not self.segments:
            return ("stop", None)
        if self.waiting_for is not None:
            target = self.waiting_for
            # A seek may land asynchronously. Never send another seek while waiting.
            row = self.segments[self.index]
            if not target <= position < row.end:
                if monotonic() - self.seek_started > 3.0:
                    return ("failed", None)
                return ("wait", None)
            self.waiting_for = None
        row = self.segments[self.index]
        if position < row.end:
            return ("wait", None)
        previous = row
        self.index += 1
        if self.index == len(self.segments):
            return ("stop", None)
        row = self.segments[self.index]
        if previous.end == row.start and row.start <= position < row.end:
            return ("wait", None)
        self.waiting_for = row.start
        self.seek_started = monotonic()
        return ("seek", row.start)
