"""Stage a Terminal /btw in the exact existing native Ask Aside dialog.

No provider invocation, copy of the composer, runner creation, new context,
or permission decision is made by this adapter. The existing dialog's explicit
Ask action is the only path that can submit the reviewed side question.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import wx

from quill.core.ai.agent_terminal_commands import SlashIntent, parse_slash
from quill.core.ai.conversation_model import ConversationModel, RecordState, SessionState
from quill.ui.agent_presenting_output import presenting


def _modal_open() -> bool:
    return bool(
        wx.GetApp()
        and any(
            isinstance(dialog, wx.Dialog) and dialog.IsModal() for dialog in wx.GetTopLevelWindows()
        )
    )


@dataclass(frozen=True, slots=True)
class AsideBinding:
    host: Any
    window: Any
    composer: Any
    model: ConversationModel
    session_id: str
    turns: tuple[Any, ...]
    runner: Any
    runner_harness: Any
    registry: Any
    transcript: str | None
    conversation: Any
    service: Any
    hosted_turns: tuple[Any, ...]
    excerpts: tuple[Any, ...]

    @classmethod
    def capture(cls, host: Any, composer: Any) -> AsideBinding | None:
        window = host.window
        model = host.model
        if not isinstance(model, ConversationModel):
            return None
        conversation = getattr(window, "_conversation", None)
        if conversation is not None:
            if conversation.model is not model:
                return None
            service = getattr(window, "_service", None)
            if service is None:
                return None
            return cls(
                host,
                window,
                composer,
                model,
                model.session.id,
                model.turns,
                None,
                None,
                None,
                None,
                conversation,
                service,
                tuple(conversation.turns),
                tuple(conversation.excerpts),
            )
        runner = getattr(window, "_runner", None)
        if getattr(window, "_model", None) is not model or runner is None:
            return None
        return cls(
            host,
            window,
            composer,
            model,
            model.session.id,
            model.turns,
            runner,
            getattr(runner, "harness", None),
            getattr(runner, "registry", None),
            window.transcript.GetValue(),
            None,
            None,
            (),
            (),
        )

    def current(self) -> bool:
        try:
            host, model = self.host, self.model
            window = host.window
            plan = getattr(window, "_plan_review_waiting", lambda: False)
            broker_waiting = getattr(getattr(window, "pending", None), "waiting", None)
            if (
                not window
                or window is not self.window
                or getattr(host, "_closed", True)
                or getattr(window, "_views", None) is not host
                or host.look.look != "terminal"
                or host.model is not model
                or model.session.id != self.session_id
                or model.turns != self.turns
                or host._composer() is not self.composer
                or not any(
                    self.composer is control
                    for control in (
                        getattr(window, "instruction", None),
                        getattr(window, "_message", None),
                    )
                )
                or presenting(window)
                or getattr(window, "_running", False)
                or getattr(window, "_busy", False)
                or getattr(window, "_held", None)
                or plan()
                or (callable(broker_waiting) and broker_waiting())
                or model.session.state
                not in (SessionState.IDLE, SessionState.DONE, SessionState.STOPPED)
                or any(record.state is RecordState.PENDING for record in model.records)
            ):
                return False
            if self.conversation is not None:
                return bool(
                    window._conversation is self.conversation
                    and self.conversation.model is model
                    and window._service is self.service
                    and tuple(self.conversation.turns) == self.hosted_turns
                    and tuple(self.conversation.excerpts) == self.excerpts
                )
            return bool(
                window._model is model
                and window._runner is self.runner
                and getattr(self.runner, "harness", None) is self.runner_harness
                and getattr(self.runner, "registry", None) is self.registry
                and window.transcript.GetValue() == self.transcript
            )
        except (AttributeError, RuntimeError):
            return False  # a destroyed wx control or a replaced conversation


def stage_aside(host: Any, composer: Any, intent: SlashIntent) -> bool:
    """Open a separate, editable question; main draft and caret remain untouched."""
    from quill.core.ai.agent_terminal_commands import SlashCommand

    if (
        intent.command is not SlashCommand.ASIDE
        or intent.error
        or host.look.look != "terminal"
        or host._composer() is not composer
        or parse_slash(composer.GetValue()) != intent
        or _modal_open()
        or presenting(host.window)
    ):
        host._announce("The side question is not available here. Your instruction is kept.")
        return False
    route = getattr(host.window, "stage_terminal_aside", None)
    if not callable(route):
        host._announce("This window cannot open a side question. Your instruction is kept.")
        return False
    try:
        binding = AsideBinding.capture(host, composer)
    except (AttributeError, RuntimeError):
        binding = None
    if binding is None or not binding.current():
        host._announce("Finish or settle the current conversation first. Your instruction is kept.")
        return False
    route(intent.arguments, binding.current)
    return True
