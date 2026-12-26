"""Agent tasks on My ChatGPT plan through QUILL's own tool loop.

Do a Document Task, Do a Project Task and every app's own task run here when
My ChatGPT plan is the connection in use. There is no Codex program: the
engine is :class:`~quill.core.ai.harness.loop_session.LoopToolSession`, the same
loop Ollama practice mode runs, so every tool call goes through the family tool
registry, the permission broker, the approval window and the activity log
exactly as it does elsewhere. This module is only the request and the parse.

**OpenAI's rules for this route, kept here and asserted by the tests**
(Sign in with ChatGPT terms and developer docs, read 2026-12-25):

- ``store: false`` and ``stream: true`` on every request; the whole
  conversation goes in ``input`` every time, never ``previous_response_id``.
- System text goes in ``instructions``, never a system-role item.
- Function tools only (:func:`responses_tools` drops anything else), and none
  of :data:`FORBIDDEN_FIELDS` is ever in a body (:func:`request_body`).
- A step counts only on ``response.completed``.
- The model is one the account lists (``/models``, visibility "list"), the
  same choice Ask on My ChatGPT plan uses; checked once per task.
- ``subscription_sharing_*`` errors keep their coded classes
  (:func:`quill.core.ai.chatgpt_errors.plan_error`): the usage limit goes down
  the existing limit path, with its sound and no guessed reset time.

Requests run only inside a task the person started, and a task is never
repeated: a step that fails ends the turn. (Only a request OpenAI refused
before answering, busy or unavailable, climbs the shared retry ladder in
:func:`~quill.core.ai.chatgpt_http.stream_sse`, as Ask's do; the plan's usage
limit, an unsupported capability and an unsupported route never do.) The
access token is asked of the account for each request and kept nowhere here.

**The log.** Lines starting ``ChatGPT tasks:`` go to quill.log:
the model, the function tool names offered, each tool call's name and call
id, each turn's end with its count of QUILL tool calls, and any
``subscription_sharing_*`` code with its ``error.param``. Never a token, the
prompt or the document's text.

wx-free, strict-typed; both openers are injectable for tests.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from quill.core.ai.chatgpt_errors import ChatGptError
from quill.core.ai.harness import AgentSpec, AIContext, HarnessCapabilities, HarnessResult
from quill.core.ai.harness.loop_session import ChatStep, LoopToolSession

__all__ = [
    "FORBIDDEN_FIELDS",
    "HARNESS_ID",
    "LOG_PREFIX",
    "SINGLE_REQUEST_SENTENCE",
    "ChatGptLoopSession",
    "ChatGptToolHarness",
    "PlanStep",
    "request_body",
    "responses_input",
    "responses_tools",
    "stream_step",
]

_log = logging.getLogger(__name__)

#: Every line of this route's log starts with this (quill.log).
LOG_PREFIX = "ChatGPT tasks:"
HARNESS_ID = "chatgpt"
#: Said when something asks this engine for a one-shot session instead of a task.
SINGLE_REQUEST_SENTENCE = (
    "My ChatGPT plan runs agent tasks here. Single requests go to the plan directly."
)

#: Fields a request on this route never carries (OpenAI's plan-sharing rules).
FORBIDDEN_FIELDS: frozenset[str] = frozenset({
    "previous_response_id",
    "background",
    "conversation",
    "max_output_tokens",
    "max_tool_calls",
    "metadata",
    "temperature",
    "top_p",
    "truncation",
    "user",
    "safety_identifier",
    "prompt",
    "multi_agent",
    "programmatic_tool_calling",
})


# -- the request ------------------------------------------------------------------ #


def responses_tools(tools: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """The loop's function definitions in the Responses API's shape; nothing else.

    ``strict`` is False because QUILL's schemas are not written for strict
    mode (every property required, no extra keys), and OpenAI's default for a
    Responses function tool is strict.
    """
    out: list[dict[str, Any]] = []
    for tool in tools:
        if not isinstance(tool, dict) or tool.get("type") != "function":
            continue  # function tools only: never a hosted or built-in tool
        function = tool.get("function") if isinstance(tool.get("function"), dict) else tool
        assert isinstance(function, dict)
        name = str(function.get("name", "") or "").strip()
        if not name:
            continue
        parameters = function.get("parameters")
        out.append({
            "type": "function",
            "name": name,
            "description": str(function.get("description", "") or ""),
            "parameters": parameters
            if isinstance(parameters, dict)
            else {"type": "object", "properties": {}},
            "strict": False,
        })
    return out


def _text_item(role: str, text: str) -> dict[str, Any]:
    kind = "output_text" if role == "assistant" else "input_text"
    return {"role": role, "content": [{"type": kind, "text": text}]}


def responses_input(messages: Sequence[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
    """``(instructions, input items)`` from the loop's chat-shaped conversation.

    A system message becomes the instructions -- never a system-role item --
    and the rest becomes the full history, every turn, every tool call and
    every tool result, because nothing is stored on OpenAI's side.
    """
    instructions: list[str] = []
    items: list[dict[str, Any]] = []
    for message in messages:
        role = str(message.get("role", "") or "")
        content = str(message.get("content", "") or "")
        if role == "system":
            if content.strip():
                instructions.append(content.strip())
        elif role == "tool":
            items.append({
                "type": "function_call_output",
                "call_id": str(message.get("tool_call_id", "") or ""),
                "output": content,
            })
        elif role == "assistant":
            if content:
                items.append(_text_item("assistant", content))
            for call in message.get("tool_calls") or []:
                function = call.get("function") or {}
                items.append({
                    "type": "function_call",
                    "call_id": str(call.get("id", "") or ""),
                    "name": str(function.get("name", "") or ""),
                    "arguments": str(function.get("arguments", "") or "{}"),
                })
        else:
            items.append(_text_item("user", content))
    return "\n\n".join(instructions), items


def request_body(
    model: str,
    instructions: str,
    items: Sequence[dict[str, Any]],
    tools: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """One request's body: only the fields this route allows."""
    body: dict[str, Any] = {
        "model": model,
        "input": list(items),
        "store": False,
        "stream": True,
    }
    if instructions.strip():
        body["instructions"] = instructions.strip()
    if tools:
        body["tools"] = list(tools)
    leaked = FORBIDDEN_FIELDS.intersection(body)
    if leaked:  # pragma: no cover - a programming error the tests catch
        raise ValueError(f"Not allowed on a ChatGPT plan: {', '.join(sorted(leaked))}")
    return body


# -- the answer ------------------------------------------------------------------- #


@dataclass(slots=True)
class PlanStep:
    """One completed answer: its text, its function calls, and OpenAI's count."""

    text: str = ""
    calls: list[tuple[str, str, dict[str, Any]]] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    events: list[str] = field(default_factory=list)


def _arguments(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    try:
        parsed = json.loads(str(raw or "") or "{}")
    except ValueError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _add_call(step: PlanStep, item: Any) -> None:
    if not isinstance(item, dict) or item.get("type") != "function_call":
        return
    call_id = str(item.get("call_id", "") or item.get("id", "") or "")
    if any(call_id == seen for seen, _n, _a in step.calls):
        return
    step.calls.append((call_id, str(item.get("name", "") or ""), _arguments(item.get("arguments"))))


def stream_step(
    token: str,
    body: dict[str, Any],
    *,
    stop: Callable[[], bool] | None = None,
    opener: Any = None,
) -> PlanStep:
    """Send *body* and read the streamed answer. Succeeds only on ``response.completed``."""
    from quill.core.ai.chatgpt_client import RESPONSES_URL, failure_from_event
    from quill.core.ai.chatgpt_http import stream_sse

    step = PlanStep()
    parts: list[str] = []
    refusal: list[str] = []
    completed = False

    def on_event(kind: str, payload: dict[str, Any]) -> None:
        nonlocal completed
        step.events.append(kind)
        if kind == "response.output_text.delta":
            parts.append(str(payload.get("delta", "") or ""))
        elif kind == "response.refusal.delta":
            refusal.append(str(payload.get("delta", "") or ""))
        elif kind == "response.output_item.done":
            _add_call(step, payload.get("item"))
        elif kind == "response.completed":
            completed = True
            response = payload.get("response") or {}
            for item in response.get("output") or []:
                _add_call(step, item)
            usage = response.get("usage") or {}
            step.input_tokens = int(usage.get("input_tokens", 0) or 0)
            step.output_tokens = int(usage.get("output_tokens", 0) or 0)
        elif kind == "response.incomplete":
            details = (payload.get("response") or {}).get("incomplete_details") or {}
            reason = str(details.get("reason", "") or "it was cut short")
            raise ChatGptError(f"OpenAI's answer was not complete ({reason}). Nothing was kept.")
        elif kind in ("response.failed", "error"):
            raise failure_from_event(payload)

    stream_sse(RESPONSES_URL, body, token=token, on_event=on_event, stop=stop, opener=opener)
    if not completed:
        raise ChatGptError("OpenAI's answer ended before it was complete. Nothing was kept.")
    step.text = "".join(parts).strip()
    if not step.text and not step.calls and refusal:
        from quill.core.ai.provider_refusals import declined_by

        raise ChatGptError(declined_by("ChatGPT", "".join(refusal)))
    return step


# -- the session ------------------------------------------------------------------ #


@dataclass
class ChatGptLoopSession(LoopToolSession):
    """The shared loop, with the closing log line."""

    plan_run: Any = None

    def run(self) -> HarnessResult:
        result = super().run()
        if self.plan_run is not None:
            self.plan_run.finished(result)
        return result


class _PlanRun:
    """One task's requests: the model check, the request, the log, the count."""

    def __init__(self, harness: ChatGptToolHarness, model: str, on_usage: Any) -> None:
        self._harness = harness
        self._chosen = model.strip()
        self._model = ""
        self._on_usage = on_usage
        self._offered = False
        self.calls_in_turn = 0
        self.session: ChatGptLoopSession | None = None

    def _stopped(self) -> bool:
        return self.session is not None and self.session.stopped()

    def _resolve_model(self, token: str) -> str:
        """The plan's model for this task, checked against the account's list once."""
        if self._model:
            return self._model
        from quill.core.ai.chatgpt_client import list_models

        account = self._harness.account
        listed = [m.slug for m in list_models(token, opener=self._harness.models_opener)]
        chosen = self._chosen or str(getattr(account, "model", "") or "").strip()
        if not chosen:
            if not listed:
                raise ChatGptError(
                    "Your ChatGPT plan lists no model QUILL can use. Nothing was sent."
                )
            chosen = listed[0]
            try:
                account.set_model(chosen)  # what Ask on the plan does with no model saved
            except Exception:  # noqa: BLE001 - used for this task even if not saved
                pass
        elif chosen not in listed:
            raise ChatGptError(
                f"Your ChatGPT plan does not list the model {chosen}, so nothing was sent. "
                "Choose another model for My ChatGPT plan in Choose Your AI."
            )
        self._model = chosen
        return chosen

    def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> ChatStep:
        from quill.core.ai.text_only import with_family_instruction

        account = self._harness.account
        token = account.access_token()
        model = self._resolve_model(token)
        offered = responses_tools(tools)
        if not self._offered:
            self._offered = True
            names = ", ".join(t["name"] for t in offered) or "none"
            _log.info("%s model %s.", LOG_PREFIX, model)
            _log.info("%s function tools offered: %s.", LOG_PREFIX, names)
        instructions, items = responses_input(messages)
        body = request_body(model, with_family_instruction(instructions), items, offered)
        try:
            step = stream_step(token, body, stop=self._stopped, opener=self._harness.opener)
        except ChatGptError as error:
            code = str(getattr(error, "provider_code", "") or "")
            if code.startswith("subscription_sharing_"):
                param = str(getattr(error, "provider_param", "") or "") or "none"
                _log.info("%s OpenAI error %s; error.param: %s.", LOG_PREFIX, code, param)
            raise
        self._count(account, model, step)
        for call_id, name, _args in step.calls:
            _log.info("%s tool call %s, call id %s.", LOG_PREFIX, name, call_id)
        self.calls_in_turn += len(step.calls)
        if not step.calls:
            self._turn_ended("completed")
        return ChatStep(text=step.text, tool_calls=tuple(step.calls))

    def _count(self, account: Any, model: str, step: PlanStep) -> None:
        """This app's local request count (decision 24) and the task's usage line."""
        data_dir = getattr(account, "data_dir", None)
        if data_dir is not None:
            from quill.core.ai.chatgpt_usage import record_request

            record_request(
                data_dir,
                str(getattr(account, "slug", "") or ""),
                input_tokens=step.input_tokens,
                output_tokens=step.output_tokens,
            )
        if self._on_usage is not None:
            from quill.core.ai.harness import TurnUsage

            self._on_usage(TurnUsage(HARNESS_ID, model, step.input_tokens, step.output_tokens))

    def _turn_ended(self, how: str) -> None:
        _log.info(
            "%s turn ended (%s); QUILL tool calls in this turn: %d.",
            LOG_PREFIX,
            how,
            self.calls_in_turn,
        )
        self.calls_in_turn = 0

    def finished(self, result: HarnessResult) -> None:
        """A run that ended other than by an answer: its turn ends here, in the log."""
        if result.status == "completed":
            return
        how = "stopped" if result.status == "cancelled" else result.status
        if result.error_code:
            how = f"{how}, {result.error_code}"
        self._turn_ended(how)


class ChatGptToolHarness:
    """Agent tasks on My ChatGPT plan, through QUILL's own loop."""

    def __init__(
        self,
        account: Any,
        *,
        model: str = "",
        opener: Any = None,
        models_opener: Any = None,
    ) -> None:
        self.account = account
        self._model = model
        self.opener = opener
        self.models_opener = models_opener

    @property
    def id(self) -> str:
        return HARNESS_ID

    @property
    def display_name(self) -> str:
        return "My ChatGPT plan, QUILL's own tool loop"

    def is_available(self) -> tuple[bool, str | None]:
        """Always here: nothing to install. The sign-in is Choose Your AI's to ask for."""
        return True, None

    def capabilities(self) -> HarnessCapabilities:
        return HarnessCapabilities(requires_oauth=True, app_tools=True)

    def start_session(
        self, agent: AgentSpec, ctx: AIContext, gateway: Any, broker: Any, emit: Any
    ) -> Any:
        """Single requests take the plan's direct route, as Codex's do (decision 21)."""
        from quill.core.ai.harness.codex_parts import RefusedSession

        return RefusedSession(SINGLE_REQUEST_SENTENCE, emit)

    def start_tool_session(
        self,
        agent: AgentSpec,
        ctx: AIContext,
        tools: Any,
        approver: Any,
        emit: Any,
        *,
        keep_open: bool = False,
        on_usage: Any = None,
        model: str = "",
    ) -> ChatGptLoopSession:
        tools.set_emit(emit)
        plan_run = _PlanRun(self, model or self._model, on_usage)
        session = ChatGptLoopSession(
            agent=agent,
            ctx=ctx,
            registry=tools,
            approver=approver,
            emit=emit,
            chat=plan_run.chat,
            name="ChatGPT",
            keep_open=keep_open,
            plan_run=plan_run,
        )
        plan_run.session = session
        return session
