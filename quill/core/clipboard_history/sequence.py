"""Mark entries, then paste them one after another (parity.md section 6, Part 2).

In the history list, Space marks an entry, full stop unmarks it and slash
clears every mark. Marks keep the order they were made in: someone marking
the parts of an address marks them in the order they go.

:class:`SequentialPaste` is what happens next. Back in the other program,
each paste puts the next marked entry, and each step has its sentence --
"2 of 5" -- which the UI announces. The last step says it is the last, and
the run then stops by itself.

Pure and wx-free. Neither class holds text beyond what was marked, and
neither puts text in its ``repr``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

__all__ = ["MarkList", "SequenceStep", "SequentialPaste"]


def _marked(count: int) -> str:
    return "1 marked" if count == 1 else f"{count} marked"


class MarkList:
    """Marked entry ids, in the order they were marked."""

    def __init__(self) -> None:
        self._ids: list[str] = []

    def __len__(self) -> int:
        return len(self._ids)

    def __contains__(self, entry_id: object) -> bool:
        return entry_id in self._ids

    def ids(self) -> list[str]:
        return list(self._ids)

    def position(self, entry_id: str) -> int:
        """Where *entry_id* is in the marked order, from 1; 0 when unmarked."""
        return self._ids.index(entry_id) + 1 if entry_id in self._ids else 0

    def mark(self, entry_id: str) -> str:
        """Mark *entry_id*; the sentence says how many are marked."""
        if entry_id in self._ids:
            return f"Already marked, {self.position(entry_id)} of {len(self._ids)}"
        self._ids.append(entry_id)
        return f"Marked, {_marked(len(self._ids))}"

    def unmark(self, entry_id: str) -> str:
        if entry_id not in self._ids:
            return "Not marked"
        self._ids.remove(entry_id)
        return f"Unmarked, {_marked(len(self._ids))}"

    def clear(self) -> str:
        had = len(self._ids)
        self._ids = []
        return "No marks to clear" if not had else "Marks cleared"

    def forget(self, entry_ids: Sequence[str]) -> None:
        """Drop ids whose entries no longer exist (deleted, evicted)."""
        gone = set(entry_ids)
        self._ids = [entry_id for entry_id in self._ids if entry_id not in gone]


@dataclass(frozen=True, slots=True)
class SequenceStep:
    """One paste in a marked run: the text, where it is in the run, and what to say."""

    text: str
    position: int
    total: int
    sentence: str

    @property
    def is_last(self) -> bool:
        return self.position == self.total

    def __repr__(self) -> str:
        return f"SequenceStep(<{len(self.text)} characters>, {self.position} of {self.total})"


class SequentialPaste:
    """Hands out the marked texts in order, one per paste."""

    def __init__(self) -> None:
        self._texts: list[str] = []
        self._next = 0

    def __repr__(self) -> str:
        return f"SequentialPaste({self._next} of {len(self._texts)})"

    @property
    def active(self) -> bool:
        return self._next < len(self._texts)

    @property
    def total(self) -> int:
        return len(self._texts)

    @property
    def remaining(self) -> int:
        return len(self._texts) - self._next

    def start(self, texts: Sequence[str]) -> str:
        """Begin a run over *texts* (empty ones dropped); the sentence for the start."""
        self._texts = [text for text in texts if text]
        self._next = 0
        count = len(self._texts)
        if count == 0:
            return "Nothing is marked. Mark entries in the history list first."
        if count == 1:
            return "Paste in order: 1 entry. The next paste puts it."
        return f"Paste in order: {count} entries. Each paste puts the next one."

    def next(self) -> SequenceStep | None:
        """The next text and its sentence, or None when the run is over."""
        if not self.active:
            return None
        text = self._texts[self._next]
        self._next += 1
        total = len(self._texts)
        position = self._next
        sentence = f"{position} of {total}"
        if position == total and total > 1:
            sentence += ", the last one"
        step = SequenceStep(text=text, position=position, total=total, sentence=sentence)
        if not self.active:
            self._texts = []
            self._next = 0
        return step

    def stop(self) -> str:
        """End the run early; the sentence says how many were left."""
        left = self.remaining
        self._texts = []
        self._next = 0
        if left <= 0:
            return "Paste in order is not running"
        return f"Paste in order stopped, {left} not pasted"
