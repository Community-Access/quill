"""Small parts of the Codex engine, kept beside it to hold its size (GATE-11).

The live-check log words for gate G3 (``docs/engineering/codex-g3-live-check.md``),
the answers to the engine's built-in approvals, the project's own-shell switch,
the session that refuses to start, and a coded error's plain sentence.
:mod:`quill.core.ai.harness.codex` imports each under its old name.

wx-free, strict-typed.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from quill.core.ai.events import AgentEvent, AgentEventKind
from quill.core.ai.harness import HarnessResult
from quill.core.error_codes import CodedError

if TYPE_CHECKING:
    from quill.core.ai.tool_gateway import Emit

__all__ = [
    "DECLINE_ANSWERS",
    "G3_LOG_PREFIX",
    "VENDOR_KINDS",
    "RefusedSession",
    "g3_call_route",
    "plain_error",
    "with_vendor_shell",
]

#: Every line the live check of gate G3 reads starts with this (quill.log).
G3_LOG_PREFIX = "Codex G3:"


def g3_call_route(call_id: str) -> str:
    """How the model reached a QUILL tool, read from the engine's call id.

    The engine names a call the model made by name ``call_...``; a call made
    from inside its own ``exec`` script is named ``exec-...``.
    """
    if call_id.startswith("exec-"):
        return "called from inside exec"
    return "called directly by the model"


#: Built-in approvals: each is declined and logged as a defect (5.3).
DECLINE_ANSWERS: dict[str, dict[str, Any]] = {
    "item/commandExecution/requestApproval": {"decision": "decline"},
    "item/fileChange/requestApproval": {"decision": "decline"},
    "execCommandApproval": {"decision": "denied"},
    "applyPatchApproval": {"decision": "denied"},
    "mcpServer/elicitation/request": {"action": "decline"},
}


#: Built-in approvals a project may turn on (decision 4), by permission kind.
VENDOR_KINDS: dict[str, str] = {
    "item/commandExecution/requestApproval": "shell",
    "item/fileChange/requestApproval": "write",
}


def with_vendor_shell(config: dict[str, Any], tools: Any) -> dict[str, Any]:
    """Codex's own shell back on for this thread, only when the project allows it."""
    if "shell" in getattr(tools, "vendor_kinds", frozenset()):
        config = {**config, "features.shell_tool": True}
    return config


class RefusedSession:
    """A session that will not start (Safe Mode, no engine, single request)."""

    def __init__(self, reason: str, emit: Emit) -> None:
        self._id = uuid.uuid4().hex
        self._reason = reason
        self._emit = emit

    @property
    def session_id(self) -> str:
        return self._id

    def run(self) -> HarnessResult:
        self._emit(AgentEvent(AgentEventKind.ERROR, self._reason))
        return HarnessResult(status="error", error=self._reason)

    def cancel(self) -> None:
        return None

    def send(self, follow_up: str) -> None:
        return None

    def end(self) -> None:
        return None


def plain_error(exc: BaseException) -> str:
    """A coded error's own sentence, without the ``[QUILL-...]`` prefix."""
    if isinstance(exc, CodedError) and exc.args:
        return str(exc.args[0])
    return "The Codex engine could not complete."
