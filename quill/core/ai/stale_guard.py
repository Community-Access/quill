"""The stale-result guard (#2622): nothing an engine delivers after Stop is applied.

A blind user who presses Stop must be able to trust that nothing acts
afterwards; they cannot see a late dialog or a late edit land. Every agent
task's :class:`~quill.core.ai.family_tools.FamilyToolRegistry` owns one
:class:`GenerationGuard`. Stop and the end of a turn advance its generation and
close it; a tool call, an approval request or a proposed edit that arrives
after that -- or carries a generation that has ended -- is discarded and
written to the activity log as ``stale_result_discarded``. It is never run,
never shown as a question and never announced: the person pressed Stop, and
that already said the task stopped.

Idea informed by Blind Pilot's local stop gate (serrebidev, MIT; a fork of
Claude Code Reader by doubletaponair). Re-implemented; no code copied.

wx-free, strict-typed, thread-safe (engines call from their own threads).
"""

from __future__ import annotations

import threading

from quill.core.ai.activity_log import ActivityEntry, ActivityLog
from quill.core.ai.tool_gateway import AgentIdentity

__all__ = ["STALE_SENTENCE", "GenerationGuard"]

#: What the engine reads in place of a discarded call's result.
STALE_SENTENCE = "The task has stopped, so this step was not run."


class GenerationGuard:
    """One task's generation counter, and the log of what arrived too late."""

    def __init__(self, activity: ActivityLog, identity: AgentIdentity) -> None:
        self._activity = activity
        self._who = identity
        self._lock = threading.Lock()
        self.generation = 0
        self._closed = False
        self._why = ""

    @property
    def closed(self) -> bool:
        return self._closed

    def close(self, why: str) -> None:
        """Advance the generation and close; *why* ends the log sentence."""
        with self._lock:
            if not self._closed:
                self.generation += 1
                self._closed = True
                self._why = why

    def stale(self, generation: int | None = None) -> bool:
        """True after :meth:`close`, or for a *generation* that is not the current one."""
        with self._lock:
            return self._closed or (generation is not None and generation != self.generation)

    def late(self, what: str, name: str, generation: int | None = None) -> bool:
        """True, after logging it, when *what* for *name* arrived too late."""
        if not self.stale(generation):
            return False
        self.discard(what, name)
        return True

    def discard(self, what: str, name: str) -> None:
        """Log one late arrival. Never emitted: nobody is asked or told about it."""
        self._activity.append(
            ActivityEntry.now(
                kind="stale_result_discarded",
                agent_id=self._who.agent_id,
                harness=self._who.harness,
                summary=f"Discarded a late {what} for {name}: "
                f"{self._why or 'the task was stopped'}.",
                detail={"tool": name, "generation": str(self.generation)},
            )
        )
