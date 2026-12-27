"""The native Terminal look is a conversation, never a shell (#5208)."""

from __future__ import annotations

import re
from collections.abc import Collection
from dataclasses import dataclass
from enum import StrEnum


class SlashCommand(StrEnum):
    STOP = "stop"
    STEER = "steer"
    PLAN = "plan"
    STATUS = "status"
    CHANGES = "changes"
    UNDO = "undo"
    MODEL = "model"
    COPY = "copy"
    EXPORT = "export"
    LOOK = "look"
    HELP = "help"
    ASIDE = "btw"


@dataclass(frozen=True, slots=True)
class SlashIntent:
    command: SlashCommand
    arguments: str
    error: str = ""


_NO_ARGS = frozenset({
    SlashCommand.STOP,
    SlashCommand.STATUS,
    SlashCommand.CHANGES,
    SlashCommand.MODEL,
    SlashCommand.COPY,
    SlashCommand.EXPORT,
    SlashCommand.HELP,
})


def parse_slash(text: str) -> SlashIntent | None:
    """Known malformed commands are local refusals, never provider prompts.

    Unknown slash words, leading whitespace, double slash, and fenced code
    are literal instructions. No shell expansion or executable command.
    """
    if not text.startswith("/") or text.startswith("//"):
        return None
    match = re.match(r"^/([^\s]+)(?:[ \t]+(.*))?", text)
    if match is None:
        return None
    try:
        command = SlashCommand(match.group(1).casefold())
    except ValueError:
        return None
    arguments = match.group(2) or ""
    if any(char in text for char in "\r\n"):
        return SlashIntent(command, arguments, "Use a single-line local command.")
    if command in _NO_ARGS and arguments.strip():
        return SlashIntent(command, arguments, "This local command takes no arguments.")
    if command == SlashCommand.STEER and not arguments.strip():
        return SlashIntent(command, arguments, "Type the steering instruction after /steer.")
    if (
        command == SlashCommand.UNDO
        and arguments.strip()
        and not re.fullmatch(r"[1-9][0-9]*", arguments.strip())
    ):
        return SlashIntent(command, arguments, "Specify a positive turn number.")
    return SlashIntent(command, arguments)


def complete_slash(
    text: str,
    available: Collection[SlashCommand] | None = None,
) -> tuple[str, ...]:
    if not text.startswith("/") or any(char.isspace() for char in text):
        return ()
    return tuple(
        "/" + command.value
        for command in SlashCommand
        if (available is None or command in available)
        and command.value.startswith(text[1:].casefold())
    )


class PromptHistory:
    """Literal previous instructions, retaining the draft at history entry."""

    def __init__(self, *, limit: int = 100) -> None:
        self._limit = max(1, limit)
        self._items: list[str] = []
        self._index: int | None = None
        self._draft = ""

    def remember(self, instruction: str) -> None:
        if instruction.strip() and (not self._items or self._items[-1] != instruction):
            self._items.append(instruction)
            del self._items[: -self._limit]
        self.reset_navigation()

    def reset_navigation(self) -> None:
        self._index = None
        self._draft = ""

    def navigation_snapshot(self) -> tuple[tuple[str, ...], int | None, str]:
        """Exact ephemeral navigation state for one native recall review."""
        return tuple(self._items), self._index, self._draft

    @property
    def navigating(self) -> bool:
        return self._index is not None

    def previous(self, current: str) -> str:
        if not self._items:
            return current
        if self._index is None:
            self._draft = current
            self._index = len(self._items)
        self._index = max(0, self._index - 1)
        return self._items[self._index]

    def next(self, current: str) -> str:
        if self._index is None:
            return current
        self._index += 1
        if self._index >= len(self._items):
            draft = self._draft
            self.reset_navigation()
            return draft
        return self._items[self._index]

    def search(self, literal: str) -> tuple[str, ...]:
        return tuple(
            item for item in reversed(self._items) if literal.casefold() in item.casefold()
        )
