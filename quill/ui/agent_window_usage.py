"""What a task used, in the task window (#2564).

Mixed into :class:`~quill.ui.agent_window.AgentWindow`, and so into every
document, app and project task window. The counting and the words are
:class:`quill.core.ai.task_usage.TaskUsage`'s; this mixin only feeds it and
shows its line.

* A finished step and a finished command are counted here, on this computer.
  Requests and tokens are whatever the AI reported through the runner's
  ``on_usage``; when it reported none the line says so, never zero.
* When a turn ends, the usage line is written in the conversation under the
  turn's summary. It is **not announced**: the turn's
  summary is the one announcement, and Turn Status says the line on request.
* A budget's 80 percent notice (project tasks) is a count, so it is spoken in
  every mode, once, and brailled with it.
"""

from __future__ import annotations

from typing import Any

from quill.core.ai import activity_stream as streams
from quill.core.ai.events import AgentEvent, AgentEventKind
from quill.core.ai.task_usage import TaskUsage

__all__ = ["AgentWindowUsageMixin"]


class AgentWindowUsageMixin:
    """Counting a turn, and saying what it used."""

    _hooks: Any
    _runner: Any

    def _usage_now(self) -> TaskUsage:
        """The task's counts: the runner's own where it keeps them, else this window's."""
        usage = getattr(getattr(self, "_runner", None), "task_usage", None)
        if isinstance(usage, TaskUsage):
            return usage
        own = self.__dict__.get("_own_usage")
        if own is None:
            own = self.__dict__["_own_usage"] = TaskUsage()
        return own

    def _watch_usage(self, runner: Any) -> None:
        """Before a turn starts: have *runner* report its model calls here."""
        usage = self.__dict__.get("_own_usage")
        theirs = getattr(runner, "task_usage", None)
        if isinstance(theirs, TaskUsage) and theirs is not usage:
            return  # a project runner counts its own, and starts each turn itself
        if usage is None:
            usage = self.__dict__["_own_usage"] = TaskUsage()
        usage.begin_turn()
        try:
            if getattr(runner, "on_usage", None) is None:
                runner.on_usage = usage.add_call
            runner.task_usage = usage  # What Shapes the AI reads the context fill from it
        except Exception:  # noqa: BLE001 - a runner that takes no hook reports nothing
            pass

    def _stream_event(self, event: AgentEvent) -> None:
        if event.kind is AgentEventKind.TOOL_CALL_COMPLETED:
            self._usage_now().steps += 1
        super()._stream_event(event)  # type: ignore[misc]

    def _count_command(self) -> None:
        self._usage_now().commands += 1

    def _usage_provider(self) -> str:
        from quill.core.ai import agent_task_words as words

        return str(words.engine_name(self._hooks.connection) or "")

    def usage_line(self) -> str:
        """This turn's usage as one sentence group; ``""`` before any turn."""
        if not self.stream.turn:  # type: ignore[attr-defined]
            return ""
        return self._usage_now().line(self._usage_provider())

    def _write_usage(self) -> None:
        """The turn ended: its usage, under its summary. Written, never announced."""
        line = self.usage_line()
        if line:
            self._write(line)  # type: ignore[attr-defined]

    def _status_extra(self) -> tuple[str, ...]:
        line = self.usage_line()
        return (line,) if line else ()

    def budget_notice(self, sentence: str) -> None:
        """A budget is 80 percent used: a count, so it is said in every mode, once."""
        if not self:
            return
        self._write(sentence)  # type: ignore[attr-defined]
        self._stream_add(streams.NOTE, sentence)  # type: ignore[attr-defined]
        said = self._speech_budget.problem(sentence)  # type: ignore[attr-defined]
        if said:
            self._tell(said)  # type: ignore[attr-defined]
