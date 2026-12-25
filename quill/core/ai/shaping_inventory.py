"""What Shapes the AI: every file and setting that changes what the AI does (#2538).

Hidden instruction files change what an AI does, and a blind person cannot
glance at a sidebar to see which ones are in play. This module is the one
answer to "why did it do that?": a read-only inventory in two scopes that are
never mixed.

* **Set up on this computer** (:func:`available_rows`): the AI in use, custom
  instructions changed from their defaults, the writing instructions files, the
  saved prompts, skills and agents, what QUILL keeps between tasks, and -- for
  the open project -- its agent instruction files, the answer to "use them?",
  the engine's own tools that are turned on and the commands that run without
  asking. *Available* means it exists; it does not mean a task read it.
* **Loaded by the current task** (:func:`loaded_rows`): what the latest turn of
  the task window was actually sent, read from the record the runner made when
  it built the turn (:attr:`ProjectTaskRunner.loaded_notes`), never worked out
  a second time. A source is listed here only when it was sent. What an engine
  does not report -- how full its context is -- is said to be unreported
  rather than guessed.

**Read-only, and local.** Nothing here writes a file, changes a setting or
sends anything. A row may carry the path of the local file behind it, so the
window can offer Edit in Your Editor and Show in Folder; the inventory itself
never opens one. A project's instruction files are shown through
:func:`quill.core.ai.project.scrub`, the same scrubbing they get before they go
to an engine, and a secret file is never read.

**Context fill** (:class:`ContextFillWatch`): said once, when a turn first
crosses 80 percent, and only when the engine reports both how much it used and
how much it holds. No engine reports the second number today, so the row says
so and nothing is announced.

The idea of one list that answers "what is shaping this?" comes from Kelly
Ford's The Chat Place (``about_you.py``, MIT). Re-implemented for QUILL; no
code copied.

wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

from quill.core.ai.shaping_available import available_rows
from quill.core.ai.shaping_rows import (
    AVAILABLE,
    CONTEXT_FILL_THRESHOLD,
    LOADED,
    NO_TASK,
    SCOPE_LABELS,
    InventoryRequest,
    ShapingRow,
    TaskLoad,
    _connection_name,
    _count,
)

__all__ = [
    "AVAILABLE",
    "CONTEXT_FILL_THRESHOLD",
    "ContextFillWatch",
    "InventoryRequest",
    "LOADED",
    "NO_TASK",
    "SCOPE_LABELS",
    "ShapingRow",
    "TaskLoad",
    "available_rows",
    "compaction_rows",
    "context_fill_sentence",
    "loaded_rows",
    "task_load_from_runner",
]


# -- context fill ------------------------------------------------------------------ #


def context_fill_sentence(used: int, window: int) -> str:
    """How full the engine's context is, by the engine's own numbers, or that it did not say."""
    if used > 0 and window > 0:
        percent = min(100, round(100 * used / window))
        return (
            f"Context: about {percent} percent full, {used:,} of {window:,} tokens, "
            "by the engine's own count."
        )
    if used > 0:
        return (
            f"Context: the engine's latest request read {used:,} tokens. It does not "
            "report how many it can hold, so how full it is is not known."
        )
    return "Context: this engine has not reported how much it has read, so nothing is known."


class ContextFillWatch:
    """Says once, per turn, that context crossed 80 percent -- when that is known.

    :meth:`update` returns the sentence the first time a turn's reported use
    reaches :data:`CONTEXT_FILL_THRESHOLD` of a reported window, and ``None``
    every other time: below the line, already told, or either number missing.
    :meth:`reset` starts a new turn.
    """

    def __init__(self) -> None:
        self._told = False

    def reset(self) -> None:
        self._told = False

    def update(self, used: int, window: int) -> str | None:
        if self._told or used <= 0 or window <= 0:
            return None
        if used / window < CONTEXT_FILL_THRESHOLD:
            return None
        self._told = True
        percent = min(100, round(100 * used / window))
        return f"The task's context is about {percent} percent full."


# -- loaded by the current task ---------------------------------------------------- #


def task_load_from_runner(
    runner: Any,
    *,
    kind: str,
    title: str,
    connection: str = "",
    running: bool = False,
    data_dir: Path | None = None,
) -> TaskLoad:
    """Read what the latest turn was given from *runner*'s own record.

    Duck-typed, so a runner that keeps no record yields a load with nothing in
    it -- and :func:`loaded_rows` then says only what is true of every task.
    """
    turn = getattr(runner, "current_turn", None)
    project = getattr(runner, "project", None)
    choice = ""
    if project is not None and data_dir is not None:
        try:
            from quill.core.ai.project_store import instruction_choice

            choice = instruction_choice(Path(data_dir), project)
        except Exception:  # noqa: BLE001 - an unreadable answer is "not known"
            choice = ""
    usage = getattr(runner, "task_usage", None)
    return TaskLoad(
        kind=kind,
        title=title,
        connection=connection,
        turn=int(getattr(turn, "number", 0) or len(getattr(runner, "turns", None) or ())),
        running=running,
        coach=bool(getattr(turn, "coach", False)),
        project_name=str(getattr(project, "name", "") or ""),
        project_root=getattr(project, "root", None),
        notes=tuple(getattr(runner, "loaded_notes", None) or ()),
        notes_choice=choice,
        earlier_turns=int(getattr(runner, "loaded_earlier_turns", 0) or 0),
        engine_tools=str(getattr(turn, "engine_tools", "") or ""),
        context_used=int(getattr(usage, "last_input_tokens", 0) or 0),
        context_window=int(getattr(usage, "context_window", 0) or 0),
    )


def _note_rows(load: TaskLoad) -> Iterable[ShapingRow]:
    for part in load.notes:
        where = f", for {part.scope}" if part.scope else ", for the whole project"
        cut = " Only the start was sent; the rest did not fit." if part.cut else ""
        path = load.project_root / part.rel if load.project_root is not None else None
        yield ShapingRow(
            LOADED,
            "loaded_note",
            f"Sent this turn: {part.rel}{where}, {part.sent:,} characters.{cut}",
            "Sent marked as the project's text, not your instructions.",
            path,
            editable=True,
        )


def _context_row(load: TaskLoad) -> ShapingRow:
    sentence = context_fill_sentence(load.context_used, load.context_window)
    return ShapingRow(LOADED, "context", sentence)


def loaded_rows(load: TaskLoad | None) -> list[ShapingRow]:
    """What the current task's latest turn was sent. Never more than was."""
    if load is None:
        return [ShapingRow(LOADED, "no_task", NO_TASK)]
    engine = _connection_name(load.connection) if load.connection else "the AI in use"
    if not load.turn:
        return [
            ShapingRow(
                LOADED,
                "no_turn",
                f"{load.title} is open on {engine}, and no instruction has been sent yet, "
                "so nothing has been loaded.",
            )
        ]
    state = "running now" if load.running else "finished"
    rows = [
        ShapingRow(
            LOADED,
            "task",
            f"{load.title}, turn {load.turn}, {state}, on {engine}.",
        ),
        ShapingRow(
            LOADED,
            "built_in",
            "Sent every turn: your instruction, and QUILL's own instructions for this "
            "kind of task.",
            "QUILL's instructions tell the engine to plan first, to propose changes for "
            "your review, and to ask before running anything. They are built in and "
            "cannot be changed by a file.",
        ),
    ]
    if load.kind != "project":
        what = "the app's own facts about what is open" if load.kind == "app" else "the document"
        rows.append(
            ShapingRow(
                LOADED,
                "on_demand",
                f"Read as the task works: {what}, through the task's tools. No instruction "
                "file, custom instruction, saved prompt or memory was loaded.",
            )
        )
        rows.append(_context_row(load))
        return rows
    if load.coach:
        rows.append(
            ShapingRow(
                LOADED,
                "coach",
                "Coach mode was on: the task could read and point, and could not "
                "change a file or run a command.",
            )
        )
    notes = list(_note_rows(load))
    if notes:
        rows.extend(notes)
    else:
        why = {
            "yes": "No agent instruction file was sent: the project has none that could be read.",
            "no": "No agent instruction file was sent: you chose not to use this project's.",
            "": "No agent instruction file was sent: you have not been asked about this "
            "project's yet.",
        }[load.notes_choice if load.notes_choice in ("yes", "no") else ""]
        rows.append(ShapingRow(LOADED, "loaded_note_none", why))
    if load.earlier_turns:
        rows.append(
            ShapingRow(
                LOADED,
                "earlier_turns",
                f"Sent this turn: what the {_count(load.earlier_turns, 'earlier turn')} of "
                "this task did, from the transcript kept on this computer.",
            )
        )
    else:
        rows.append(
            ShapingRow(
                LOADED,
                "earlier_turns",
                "No earlier turn was sent: this is the first turn of the task."
                if load.turn <= 1
                else "No earlier turn was sent with this one.",
            )
        )
    if load.engine_tools:
        rows.append(ShapingRow(LOADED, "engine_tools", load.engine_tools))
    rows.append(_context_row(load))
    return rows


def compaction_rows() -> list[ShapingRow]:
    """The session's compaction history, timestamped, for the loaded scope."""
    from quill.core.ai.compaction import compaction_history

    history = compaction_history()
    if not history:
        return [
            ShapingRow(
                LOADED,
                "compaction",
                "Conversation history: nothing has been condensed in this session.",
                "A long Ask conversation is condensed when it outgrows the AI's context: "
                "older turns become one summary, and QUILL says so once when it happens. "
                "A task turn is never condensed; each turn starts its own session.",
            )
        ]
    return [
        ShapingRow(LOADED, "compaction", f"Conversation condensed. {event.sentence}")
        for event in history
    ]
