"""Review reminders kept for the open review only, scoped to its exact revision."""

from __future__ import annotations

from dataclasses import dataclass, field

_ITEMS = (
    "Read changed files and unavailable patches",
    "Check keyboard and screen reader behavior",
    "Review tests and checks",
    "Resolve or reply to conversations",
)


@dataclass
class Checklist:
    done: set[tuple[str, int]] = field(default_factory=set)

    def toggle(self, head: str, index: int) -> None:
        self.done.symmetric_difference_update({(head, index)})

    def rows(self, head: str) -> list[str]:
        return [
            ("Done: " if (head, i) in self.done else "To do: ") + s for i, s in enumerate(_ITEMS)
        ]
