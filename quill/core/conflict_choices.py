"""The per-hunk answers of the merge-conflict walker, with no default.

The walker used to start every hunk on "Your version", so pressing Apply All
once resolved a five-conflict file by silently dropping the other side of four
conflicts nobody had read. Here a hunk has *no* answer until the person gives
one, :meth:`ConflictChoices.first_unresolved` names the first without one, and a
manual replacement is its own kind of answer -- not a string that happens to
equal ``"ours"``.
"""

from __future__ import annotations

from quill.core.local_git import Resolution

__all__ = ["ConflictChoices", "KEEP_KINDS"]

KEEP_KINDS = ("ours", "theirs", "both")


class ConflictChoices:
    """One answer (or none yet) for each conflict hunk."""

    def __init__(self, count: int) -> None:
        self._answers: list[Resolution | None] = [None] * count
        self._manual: list[str] = [""] * count

    def __len__(self) -> int:
        return len(self._answers)

    def answer(self, index: int) -> Resolution | None:
        return self._answers[index]

    def manual_text(self, index: int) -> str:
        """The replacement typed for this hunk, kept per hunk (never shared)."""
        return self._manual[index]

    def clear(self, index: int) -> None:
        self._answers[index] = None

    def keep(self, index: int, kind: str) -> None:
        if kind not in KEEP_KINDS:
            raise ValueError(f"unknown keep choice: {kind!r}")
        self._answers[index] = kind

    def set_manual(self, index: int, text: str) -> None:
        self._manual[index] = text
        self._answers[index] = ("manual", text)

    def first_unresolved(self) -> int | None:
        for index, answer in enumerate(self._answers):
            if answer is None:
                return index
        return None

    def resolutions(self) -> list[Resolution]:
        """Every answer, in order. Raises when one is still missing."""
        missing = self.first_unresolved()
        if missing is not None:
            raise ValueError(f"conflict {missing + 1} has no choice yet")
        return [answer for answer in self._answers if answer is not None]
