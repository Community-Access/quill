"""Native multi-step tool-calling loop (PRD §8.1, §10, §14).

The base Native harness does a single generate-and-apply pass. This module adds
the real agent loop: the model takes multiple steps, each either a **tool call**
(read selection, read document, replace selection, apply a patch, run a command)
or a **final** answer. Every tool call goes through the
:class:`~quill.core.ai.tool_gateway.SafeEditorToolGateway`, so the broker's
permission checks, the diff preview, undo checkpoints, and the audit log all apply
to every step; every step emits normalized :class:`AgentEvent`s.

The loop is provider-neutral and fully testable because the model is abstracted
behind :class:`ToolPlanner`: ``next_step`` returns the next :class:`ToolStep`
given the agent, context, and the transcript so far. A real planner wraps a
function-calling model; tests use a scripted planner. The loop never references
wx.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

from quill.core.ai.agent_tools import MUTATING_TOOL_NAMES
from quill.core.ai.events import AgentEvent, AgentEventKind
from quill.core.ai.harness import AgentSpec, AIContext, HarnessResult
from quill.core.ai.tool_gateway import Emit, PermissionDeniedError, SafeEditorToolGateway

__all__ = [
    "ToolStep",
    "ToolResult",
    "ToolPlanner",
    "run_tool_loop",
    "MAX_STEPS",
    "STEP_LIMIT_STATUS",
    "DECLINED_AGAIN",
]

MAX_STEPS = 8

#: The status of a run that hit the step cap before the model gave a final
#: answer. It is not ``"completed"``: the task did not finish (#2814), and
#: :attr:`HarnessResult.ok` is False for it.
STEP_LIMIT_STATUS = "incomplete"

#: What the planner is told when it re-proposes, word for word, a change the
#: user already declined this turn. The proposal is not shown again.
DECLINED_AGAIN = "The user already declined this exact change. Do not propose it again."


@dataclass(frozen=True, slots=True)
class ToolStep:
    """One planner decision: a tool call, or the final answer.

    ``kind`` is ``"tool"`` or ``"final"``. For a tool step, ``tool`` is the tool
    name and ``args`` its string arguments (e.g. ``{"text": ...}``,
    ``{"proposed": ..., "original": ...}``, ``{"command_id": ...}``). For a final
    step, ``final_text`` is the answer.
    """

    kind: str
    tool: str = ""
    args: dict[str, str] = field(default_factory=dict)
    final_text: str = ""


@dataclass(frozen=True, slots=True)
class ToolResult:
    """The recorded outcome of a tool step, fed back to the planner."""

    tool: str
    ok: bool
    output: str


class ToolPlanner(Protocol):
    """Decides the next step given the running transcript."""

    def next_step(
        self, agent: AgentSpec, ctx: AIContext, transcript: tuple[ToolResult, ...]
    ) -> ToolStep: ...


def _dispatch(gateway: SafeEditorToolGateway, step: ToolStep) -> str:
    """Run one tool step against the gateway via the shared tool surface."""
    from quill.core.ai.agent_tools import execute_tool

    return execute_tool(gateway, step.tool, step.args)


def _completion_text(transcript: list[ToolResult], applied_edit: bool) -> str:
    """A human answer when the model ran out of steps without a ``final``.

    After an applied edit, confirm the change (so the chat never surfaces a raw
    ``"True"``). Otherwise fall back to the most recent readable tool output.
    """
    if applied_edit:
        return "Done. I applied the change to your document."
    for result in reversed(transcript):
        if result.ok and result.tool not in MUTATING_TOOL_NAMES and result.output:
            return result.output
    return ""


def _step_limit_error(max_steps: int, applied_edit: bool) -> str:
    """Say plainly that the run stopped unfinished, and what it left behind."""
    said = f"Stopped after {max_steps} steps without finishing."
    if applied_edit:
        said += " The change it made is in your document; press Control Z to undo it."
    return said


def _proposal_key(step: ToolStep) -> tuple[str, tuple[tuple[str, str], ...]]:
    return step.tool, tuple(sorted(step.args.items()))


def run_tool_loop(
    planner: ToolPlanner,
    agent: AgentSpec,
    ctx: AIContext,
    gateway: SafeEditorToolGateway,
    emit: Emit,
    *,
    max_steps: int = MAX_STEPS,
    on_result: Callable[[ToolResult], None] | None = None,
) -> HarnessResult:
    """Drive the planner against the gateway until a final answer or the cap.

    A denied permission is *not* fatal: it is recorded in the transcript so the
    planner can choose another path. An unknown tool or a gateway exception ends
    the run with an error result. Reaching ``max_steps`` ends the run with
    :data:`STEP_LIMIT_STATUS` -- never ``"completed"`` -- an error saying so, and
    whatever final text is available.

    A mutating step the user already declined this turn, proposed again with the
    same arguments, is not shown to them again: the planner is told it was
    declined (:data:`DECLINED_AGAIN`) and must choose another path.

    ``on_result``, when given, receives every :class:`ToolResult` as it is
    recorded, including the last one, which the planner never sees when the cap
    ends the run -- so a caller can report exactly the edits that were applied.
    """
    emit(AgentEvent(AgentEventKind.AGENT_STARTED, f"{agent.display_name} started."))
    transcript: list[ToolResult] = []
    applied_edit = False
    declined: set[tuple[str, tuple[tuple[str, str], ...]]] = set()

    def record(result: ToolResult) -> None:
        transcript.append(result)
        if on_result is not None:
            on_result(result)

    for _ in range(max_steps):
        step = planner.next_step(agent, ctx, tuple(transcript))

        if step.kind == "final":
            emit(AgentEvent(AgentEventKind.AGENT_COMPLETED, f"{agent.display_name} finished."))
            return HarnessResult(status="completed", final_text=step.final_text)

        # One edit per turn: once a change has landed, a further edit request means
        # the model is looping instead of finishing (it never emitted a final). Stop
        # cleanly with what we have rather than re-applying / duplicating the edit.
        if applied_edit and step.tool in MUTATING_TOOL_NAMES:
            emit(AgentEvent(AgentEventKind.AGENT_COMPLETED, f"{agent.display_name} finished."))
            return HarnessResult(
                status="completed", final_text=_completion_text(transcript, applied_edit)
            )

        if step.tool in MUTATING_TOOL_NAMES and _proposal_key(step) in declined:
            # The user said no to this exact change a moment ago; asking again
            # unchanged would only make them say no twice (#2814).
            record(ToolResult(step.tool, ok=False, output=DECLINED_AGAIN))
            emit(AgentEvent(AgentEventKind.TOOL_CALL_DENIED, f"{step.tool} declined."))
            continue

        emit(AgentEvent(AgentEventKind.TOOL_CALL_REQUESTED, f"{agent.display_name}: {step.tool}"))
        try:
            output = _dispatch(gateway, step)
        except PermissionDeniedError as exc:
            # Recoverable: tell the planner and let it adapt.
            record(ToolResult(step.tool, ok=False, output=str(exc)))
            emit(AgentEvent(AgentEventKind.TOOL_CALL_DENIED, f"{step.tool} denied."))
            continue
        except Exception as exc:  # unknown tool / gateway failure: end the run
            emit(AgentEvent(AgentEventKind.ERROR, f"{step.tool} failed."))
            return HarnessResult(status="error", error=str(exc))

        record(ToolResult(step.tool, ok=True, output=output))
        emit(AgentEvent(AgentEventKind.TOOL_CALL_COMPLETED, f"{step.tool} done."))
        if step.tool in MUTATING_TOOL_NAMES:
            if output == "True":
                applied_edit = True
            elif output == "False":
                declined.add(_proposal_key(step))

    emit(AgentEvent(AgentEventKind.WARNING, "Agent reached the step limit."))
    return HarnessResult(
        status=STEP_LIMIT_STATUS,
        final_text=_completion_text(transcript, applied_edit),
        error=_step_limit_error(max_steps, applied_edit),
    )
