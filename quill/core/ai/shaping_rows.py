"""The rows of What Shapes the AI, and the words they share (#2538).

The types every half of the inventory uses: a :class:`ShapingRow`, the request
for what is set up (:class:`InventoryRequest`) and the record of what one turn
was sent (:class:`TaskLoad`). :mod:`quill.core.ai.shaping_inventory` is the
module to import; this one exists so its two halves can share these.

wx-free and strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

AVAILABLE = "available"
LOADED = "loaded"

#: What the window calls the two scopes, never retyped.
SCOPE_LABELS: dict[str, str] = {
    AVAILABLE: "Set up on this computer",
    LOADED: "Loaded by the current task",
}

#: The one row of the loaded scope when no task window is open.
NO_TASK = (
    "No AI task is open, so nothing has been loaded. Open Do a Document Task or "
    "Do a Project Task, send an instruction, and this list shows what that turn was given."
)

#: The share of an engine's context at which fill is announced, once a turn.
CONTEXT_FILL_THRESHOLD = 0.8

_CONNECTION_NAMES: dict[str, str] = {
    "free": "QUILL's free AI",
    "copilot": "GitHub Copilot",
    "codex": "Codex on your ChatGPT plan",
    "chatgpt": "your ChatGPT subscription",
    "own_key": "your own AI key",
    "auto": "Auto, which picks a connection for each request",
}


@dataclass(frozen=True, slots=True)
class ShapingRow:
    """One thing that shapes the AI, as a sentence.

    ``path`` is the local file behind the row, when there is one;
    ``editable`` says whether it is text a person edits (an instruction file)
    rather than a store QUILL keeps (a JSON file), which is shown in its folder
    but not opened for editing.
    """

    scope: str
    kind: str
    sentence: str
    detail: str = ""
    path: Path | None = None
    editable: bool = False


@dataclass(frozen=True, slots=True)
class InventoryRequest:
    """What the caller knows: where data lives, and what is open."""

    data_dir: Path
    settings: Any = None
    document_path: Path | None = None
    project: Any = None
    #: The connection in use, when the service has told the caller; else the
    #: stored ``ai_connection`` setting is read.
    connection: str = ""


@dataclass(frozen=True, slots=True)
class TaskLoad:
    """What the latest turn of one task window was given. Facts only."""

    #: ``document``, ``project`` or ``app``.
    kind: str
    title: str
    connection: str = ""
    turn: int = 0
    running: bool = False
    coach: bool = False
    project_name: str = ""
    project_root: Path | None = None
    #: The project's instruction files this turn was sent
    #: (:class:`~quill.core.ai.project_store.InstructionPart`).
    notes: tuple[Any, ...] = ()
    #: ``yes``, ``no`` or "" (not asked): the stored answer to "use them?".
    notes_choice: str = ""
    earlier_turns: int = 0
    engine_tools: str = ""
    #: Tokens the engine reported for its latest request, and how many it
    #: holds; 0 when the engine did not say.
    context_used: int = 0
    context_window: int = 0


# -- small words ----------------------------------------------------------------- #


def _count(number: int, one: str, many: str | None = None) -> str:
    return f"1 {one}" if number == 1 else f"{number} {many or one + 's'}"


def _preview(text: str, limit: int = 2000) -> str:
    text = text.strip()
    return text if len(text) <= limit else text[:limit].rstrip() + " ... (more in the file)"


def _connection_name(connection: str) -> str:
    return _CONNECTION_NAMES.get(connection, connection or "none chosen")
