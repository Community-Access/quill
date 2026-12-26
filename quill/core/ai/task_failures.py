"""Why an agent task stopped, in one plain sentence per layer (#2612, #2617) -- wx-free.

The agent and task windows (Do a Document Task, Do a Project Task, an app's
own task) used to say whatever text an engine handed back -- often a coded
error with its ``[QUILL-...]`` prefix, sometimes "refused" for five different
faults. A blind developer cannot glance at a log or a proxy to see *which*
layer failed, so the sentence has to say it:

- **Which layer:** your sign-in, the network, the provider refusing, a usage
  or rate limit, one of the task's tools, or QUILL itself (:class:`Layer`).
- **What to do next:** one remedy sentence, never a key to press -- keys are
  rebindable and differ between QUILL and QUILL Lite, and the result sentence
  is spoken in both.
- **Never retried.** No sentence promises a retry, and the remedies for a
  limit say that nothing was sent again (#2527: an agent task is never retried
  automatically).
- **The raw detail is one line away.** :attr:`Explanation.detail` keeps the
  engine's own words; the window writes it on the next transcript line and
  speaks only the sentence.

:data:`EXPLANATIONS` is the table, keyed by error code. Every
:class:`~quill.core.error_codes.CodedError` that the modules in
:data:`AGENT_ERROR_MODULES` define has a row; ``tests/unit/core/ai/
test_task_failures.py`` walks those modules so a new error class fails until
somebody writes its sentence (GATE-EC style).

**A declined reply is not a failure** (consolidated from #2536): an empty
completion, or an answer that is a refusal, or a provider's content-policy
refusal, ends the task as *Declined* -- named once, with a scoped next step,
never retried, never counted as a failure, and never a reason to switch
providers (:func:`is_declined_reply`).

**A limit is a pause, not a failure** (#2617): :func:`paused_sentence` says
which limit and when it resets, when the provider said; when it did not, the
sentence says QUILL cannot tell. The task resumes only when the person asks.

Idea informed by Visual Studio Code (Microsoft, MIT; readable confirmation and
tool failures in Accessible View) and Blind Pilot (serrebidev, MIT; a fork of
Claude Code Reader by doubletaponair; distinguishing which layer refused, and
plan-limit holds with a reset time). Re-implemented; no code copied.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

__all__ = [
    "AGENT_ERROR_MODULES",
    "CODEX_LIMIT",
    "CODEX_SIGNED_OUT",
    "DECLINED_REMEDY",
    "DECLINED_SENTENCE",
    "EXPLANATIONS",
    "Explanation",
    "LIMIT_CODES",
    "Layer",
    "Settled",
    "limit_words",
    "paused_status",
    "settle",
    "TASK_INTERNAL",
    "TASK_LIMIT",
    "TASK_NETWORK",
    "explain",
    "failure_code",
    "is_declined_reply",
    "paused_sentence",
    "reset_phrase",
]


class Layer(StrEnum):
    """Where a task failed -- the first thing the sentence says."""

    SIGN_IN = "sign-in"
    NETWORK = "network"
    PROVIDER = "provider"
    LIMIT = "limit"
    TOOL = "tool"
    QUILL = "quill"
    DECLINED = "declined"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class Explanation:
    """One failure, said plainly: the layer, the sentence, the next step, the raw words."""

    layer: Layer
    sentence: str
    remedy: str = ""
    code: str = ""
    detail: str = ""

    @property
    def spoken(self) -> str:
        """What the window writes and speaks: the sentence, then the remedy."""
        return f"{self.sentence} {self.remedy}".strip()

    @property
    def is_limit(self) -> bool:
        return self.layer is Layer.LIMIT


#: Codes a harness reports without an exception class of its own.
TASK_NETWORK = "QUILL-AI-TASK-NETWORK"
TASK_INTERNAL = "QUILL-AI-TASK-INTERNAL"
TASK_LIMIT = "QUILL-AI-TASK-LIMIT"
CODEX_LIMIT = "QUILL-AI-TASK-CODEX-LIMIT"
CODEX_SIGNED_OUT = "QUILL-AI-TASK-CODEX-SIGNED-OUT"

#: The modules whose coded errors an agent or task window can surface. The
#: test walks each one and fails on a CodedError subclass without a row.
AGENT_ERROR_MODULES: tuple[str, ...] = (
    "quill.core.ai.gateway_errors",
    "quill.core.ai.chatgpt_errors",
    "quill.core.ai.copilot_chat_parts",
    "quill.core.ai.own_key",
    "quill.core.ai.own_key_gemini",
    "quill.core.ai.codex_app_server",
    "quill.core.ai.agent_session",
    "quill.core.ai.backend",
    "quill.core.ai.family_tools",
    "quill.core.ai.change_set",
    "quill.core.ai.checkpoints",
)

_NOTHING_RETRIED = "Nothing was retried."
_SIGN_IN_AGAIN = "Sign in again from Choose Your AI in the AI menu, then send the task again."
_CHOOSE_ANOTHER = "Choose another AI from Choose Your AI in the AI menu if you need to go on now."
_REPORT = (
    "Save your work, then report it from the Help menu; the details are on the next "
    "line of the conversation."
)

#: ``code -> (layer, sentence, remedy)``. Sentences name the layer first.
EXPLANATIONS: dict[str, tuple[Layer, str, str]] = {
    # -- QUILL's free hosted AI --------------------------------------------------
    "QUILL-AI-GATEWAY-FAILED": (
        Layer.PROVIDER,
        "QUILL's free AI service could not answer this request.",
        f"{_NOTHING_RETRIED} Send the task again in a moment.",
    ),
    "QUILL-AI-GATEWAY-OFFLINE": (
        Layer.NETWORK,
        "Your computer could not reach the internet, so the task stopped.",
        "Check your connection, then send the task again. Nothing was sent.",
    ),
    "QUILL-AI-GATEWAY-CERTIFICATE": (
        Layer.NETWORK,
        "The connection to QUILL's AI service could not be verified as secure, so "
        "the task stopped.",
        "If security software or a work network inspects secure connections, allow "
        "QUILL through it. Nothing was sent.",
    ),
    "QUILL-AI-GATEWAY-UNREACHABLE": (
        Layer.NETWORK,
        "The network could not reach QUILL's AI service, so the task stopped.",
        "If other sites work, a firewall, VPN or proxy may be blocking it. Nothing was sent.",
    ),
    "QUILL-AI-GATEWAY-SIGNED-OUT": (
        Layer.SIGN_IN,
        "This computer is no longer signed in to QUILL's AI service.",
        _SIGN_IN_AGAIN,
    ),
    "QUILL-AI-GATEWAY-QUOTA": (
        Layer.LIMIT,
        "your QUILL AI allowance is used up",
        "",
    ),
    "QUILL-AI-GATEWAY-TOO-LARGE": (
        Layer.PROVIDER,
        "QUILL's free AI service refused the request because it is larger than the "
        "free service takes.",
        "Work on a shorter part, or use your own API key. Nothing was sent.",
    ),
    "QUILL-AI-GATEWAY-PAUSED": (
        Layer.PROVIDER,
        "QUILL's free AI service is paused just now, so it refused the request.",
        _CHOOSE_ANOTHER,
    ),
    "QUILL-AI-GATEWAY-SERVICE": (
        Layer.PROVIDER,
        "QUILL's free AI service had a problem of its own and could not answer.",
        f"{_NOTHING_RETRIED} Send the task again in a moment; nothing was used.",
    ),
    # -- a ChatGPT plan -------------------------------------------------------------
    "QUILL-AI-CHATGPT-FAILED": (
        Layer.PROVIDER,
        "ChatGPT did not produce an answer for this task.",
        f"{_NOTHING_RETRIED} Check the model in Use My ChatGPT Subscription.",
    ),
    "QUILL-AI-CHATGPT-SIGNIN": (
        Layer.SIGN_IN,
        "Signing in to ChatGPT did not finish.",
        "Choose Continue with ChatGPT again, and finish in the browser.",
    ),
    "QUILL-AI-CHATGPT-SIGNED-OUT": (
        Layer.SIGN_IN,
        "Your ChatGPT sign-in has ended; OpenAI no longer accepts it.",
        _SIGN_IN_AGAIN,
    ),
    "QUILL-AI-CHATGPT-LIMIT": (Layer.LIMIT, "your ChatGPT plan's usage limit is reached", ""),
    "QUILL-AI-CHATGPT-BUSY": (Layer.LIMIT, "OpenAI asked QUILL to slow down", ""),
    "QUILL-AI-CHATGPT-UNAVAILABLE": (
        Layer.PROVIDER,
        "OpenAI says your ChatGPT plan cannot be used from other apps just now.",
        _CHOOSE_ANOTHER,
    ),
    "QUILL-AI-CHATGPT-USAGE-UNAVAILABLE": (
        Layer.PROVIDER,
        "OpenAI could not check your ChatGPT plan's usage, so it refused the request.",
        f"{_NOTHING_RETRIED} Send the task again later.",
    ),
    "QUILL-AI-CHATGPT-UNSUPPORTED": (
        Layer.PROVIDER,
        "ChatGPT refused the request: a plan used from other apps does not take this "
        "kind of request.",
        f"{_NOTHING_RETRIED} Use an AI with your own key for it.",
    ),
    "QUILL-AI-CHATGPT-ROUTE": (
        Layer.PROVIDER,
        "OpenAI does not let a ChatGPT plan be used this way from other apps, so the task stopped.",
        f"{_NOTHING_RETRIED} {_CHOOSE_ANOTHER}",
    ),
    # -- GitHub Copilot ---------------------------------------------------------------
    "QUILL-AI-COPILOT-CHAT-FAILED": (
        Layer.PROVIDER,
        "GitHub Copilot could not answer this task.",
        f"{_NOTHING_RETRIED} Send the task again, or choose another AI.",
    ),
    "QUILL-AI-COPILOT-SIGNIN-ENDED": (
        Layer.SIGN_IN,
        "Your GitHub sign-in for Copilot has ended; GitHub no longer accepts it.",
        _SIGN_IN_AGAIN,
    ),
    "QUILL-AI-COPILOT-LIMIT": (Layer.LIMIT, "your GitHub Copilot limit is reached", ""),
    "QUILL-AI-COPILOT-POLICY-OFF": (
        Layer.PROVIDER,
        "GitHub refused the request: Copilot is switched off for this account by its "
        "plan or organisation.",
        _CHOOSE_ANOTHER,
    ),
    "QUILL-AI-COPILOT-REFUSED": (
        Layer.QUILL,
        "QUILL did not start the task, because AI is off in Safe Mode.",
        "Restart QUILL without Safe Mode to use AI.",
    ),
    # -- the person's own key ---------------------------------------------------------
    "QUILL-AI-OWN-KEY-FAILED": (
        Layer.PROVIDER,
        "Your AI provider did not produce an answer for this task.",
        f"{_NOTHING_RETRIED} Check the provider, model and account credit in Use My Own API Key.",
    ),
    "QUILL-AI-OWN-KEY-REJECTED": (
        Layer.SIGN_IN,
        "Your AI provider refused the saved key: it is wrong, revoked or restricted.",
        "Paste the key again in Use My Own API Key and test it.",
    ),
    "QUILL-AI-OWN-KEY-CANCELLED": (
        Layer.QUILL,
        "You stopped the request; nothing more will arrive from it.",
        "",
    ),
    "QUILL-AI-OWN-KEY-GEMINI-BUSY": (Layer.LIMIT, "Google Gemini is busy or rate limited", ""),
    # -- the Codex engine -------------------------------------------------------------
    "QUILL-AI-CODEX-FAILED": (
        Layer.PROVIDER,
        "The Codex engine could not do what was asked.",
        f"{_NOTHING_RETRIED} Send the task again, or choose another AI.",
    ),
    "QUILL-AI-CODEX-BINARY-UNVERIFIED": (
        Layer.QUILL,
        "QUILL did not start the Codex engine, because its program is missing or is "
        "not the one this version of QUILL expects.",
        "Reinstall QUILL, or choose another AI.",
    ),
    "QUILL-AI-CODEX-SAFE-MODE": (
        Layer.QUILL,
        "QUILL did not start the Codex engine, because AI is off in Safe Mode.",
        "Restart QUILL without Safe Mode to use AI.",
    ),
    "QUILL-AI-CODEX-PROTOCOL": (
        Layer.PROVIDER,
        "The Codex engine stopped answering or sent something QUILL could not read.",
        f"{_NOTHING_RETRIED} Send the task again.",
    ),
    "QUILL-AI-CODEX-RPC": (
        Layer.PROVIDER,
        "The Codex engine refused a request from QUILL.",
        f"{_NOTHING_RETRIED} The details are on the next line of the conversation.",
    ),
    CODEX_LIMIT: (Layer.LIMIT, "your ChatGPT plan's usage limit is reached", ""),
    CODEX_SIGNED_OUT: (
        Layer.SIGN_IN,
        "Your ChatGPT sign-in has ended, so the Codex engine stopped.",
        _SIGN_IN_AGAIN,
    ),
    # -- QUILL's own agent and tools ----------------------------------------------------
    "QUILL-AI-AGENT-SESSION": (
        Layer.PROVIDER,
        "The AI could not complete the task.",
        f"{_NOTHING_RETRIED} Check the AI in Choose Your AI, then send the task again.",
    ),
    "QUILL-AI-BACKEND-CONTEXT-EXCEEDED": (
        Layer.PROVIDER,
        "The AI refused the request because it is longer than the model can read at once.",
        "Work on a shorter part, or choose a model that reads more.",
    ),
    "QUILL-AI-FAMILYTOOL-INVALID": (
        Layer.TOOL,
        "One of the task's tools was used in a way QUILL does not allow, so the task stopped.",
        f"{_NOTHING_RETRIED} Send the task again in other words.",
    ),
    "QUILL-AI-CHANGESET-FAILED": (
        Layer.TOOL,
        "A proposed change could not be applied, so the task stopped.",
        "Your files are as the last accepted change left them; send the task again.",
    ),
    "QUILL-AI-CHECKPOINT-FAILED": (
        Layer.TOOL,
        "QUILL could not save the copy it keeps for Undo Last Turn, so it stopped the "
        "task before changing anything more.",
        "Check there is space on the drive, then send the task again.",
    ),
    # -- codes a harness gives without a class ------------------------------------------
    TASK_NETWORK: (
        Layer.NETWORK,
        "The network connection to the AI failed, so the task stopped.",
        f"{_NOTHING_RETRIED} Check your connection, then send the task again.",
    ),
    TASK_INTERNAL: (
        Layer.QUILL,
        "The task stopped on an error QUILL did not expect, so this is likely a fault "
        "in QUILL rather than in your AI.",
        f"{_NOTHING_RETRIED} {_REPORT}",
    ),
    TASK_LIMIT: (Layer.LIMIT, "your AI provider's usage or rate limit is reached", ""),
}

#: The codes that pause a task instead of failing it (#2617).
LIMIT_CODES: frozenset[str] = frozenset(
    code for code, (layer, _s, _r) in EXPLANATIONS.items() if layer is Layer.LIMIT
)

DECLINED_SENTENCE = "The AI declined this request."
DECLINED_REMEDY = (
    "It was not sent again. Rewording the request, or asking for a smaller part of it, may help."
)

_CODE_PREFIX = re.compile(r"^\s*\[(QUILL-[A-Z0-9-]+)\]\s*")
#: A provider's own words for a limit, when it gives no code. Deliberately narrow.
_LIMIT_WORDS = re.compile(
    r"\b(rate[ -]?limit(?:ed)?|usage limit|quota (?:is )?(?:exceeded|reached|used up)|"
    r"too many requests|plan limit)\b",
    re.IGNORECASE,
)


def failure_code(error: BaseException) -> str:
    """The code to file *error* under: its own, a network failure, or QUILL's fault."""
    from quill.core.error_codes import CodedError

    if isinstance(error, CodedError) and error.code:
        return error.code
    if isinstance(error, OSError):  # ConnectionError, TimeoutError, URLError
        return TASK_NETWORK
    return TASK_INTERNAL


def _known_sentence_code(text: str) -> str:
    """Codes for sentences a harness says without a class (Codex's own)."""
    from quill.core.ai.harness import codex

    if text == codex.LIMIT_SENTENCE:
        return CODEX_LIMIT
    from quill.core.ai.harness.codex_errors import ACTED_THEN_SIGNED_OUT

    # Its sentences, matched not copied.
    if text in (codex._SIGNED_OUT, ACTED_THEN_SIGNED_OUT):  # noqa: SLF001
        return CODEX_SIGNED_OUT
    return ""


def explain(error: str, code: str = "") -> Explanation:
    """The plain explanation of a task's *error* text (and *code*, when known).

    The code comes from the harness when it had the exception, else from the
    ``[QUILL-...]`` prefix a coded error prints, else from a sentence a harness
    says without a class. With none of those, a provider's limit words still
    make it a limit; anything else keeps its own words (:attr:`Layer.UNKNOWN`).
    """
    raw = (error or "").strip()
    match = _CODE_PREFIX.match(raw)
    plain = raw[match.end() :] if match else raw
    found = code or (match.group(1) if match else "") or _known_sentence_code(raw)
    from quill.core.ai.picture_declines import is_declined_failure

    row = EXPLANATIONS.get(found)
    vague = row is None or row[0] is Layer.PROVIDER
    if vague and is_declined_failure(plain):
        # A content or safety refusal is a decline, whichever route said it.
        return Explanation(Layer.DECLINED, DECLINED_SENTENCE, DECLINED_REMEDY, found, raw)
    if row is None and _LIMIT_WORDS.search(plain):
        found = TASK_LIMIT
        row = EXPLANATIONS[found]
    if row is None:
        return Explanation(Layer.UNKNOWN, plain or "The task could not finish.", "", found, "")
    layer, sentence, remedy = row
    return Explanation(layer, sentence, remedy, found, raw)


def is_declined_reply(text: str, *, acted: bool) -> bool:
    """Whether a finished task's reply is a decline rather than an answer.

    An empty completion from a task that did nothing, or a short reply that
    opens by refusing (:func:`quill.core.ai.picture_declines.is_declined`, the
    same conservative classifier the Pictures declines use). A task that
    *acted* -- changed something -- is never called declined.
    """
    if acted:
        return False
    plain = (text or "").strip()
    if not plain:
        return True
    from quill.core.ai.picture_declines import is_declined

    return is_declined(plain)


def _clock(moment: datetime) -> str:
    hour = moment.hour % 12 or 12
    return f"{hour}:{moment.minute:02d} {'AM' if moment.hour < 12 else 'PM'}"


def _parse(reset_at: str | float | int | None) -> datetime | None:
    if reset_at is None or reset_at == "":
        return None
    if isinstance(reset_at, (int, float)):
        return datetime.fromtimestamp(float(reset_at), tz=UTC)
    text = str(reset_at).strip()
    if text.isdigit():
        return datetime.fromtimestamp(float(text), tz=UTC)
    try:
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def reset_phrase(reset_at: str | float | int | None, *, now: datetime | None = None) -> str:
    """When a limit resets: "it resets at 3:40 PM", "... on December 19 at ...", or "".

    Local time, because the person reads a clock on their own wall.
    """
    moment = _parse(reset_at)
    if moment is None:
        return ""
    local = moment.astimezone()
    today = (now or datetime.now().astimezone()).astimezone(local.tzinfo)
    if local.date() == today.date():
        return f"it resets at {_clock(local)}"
    return f"it resets on {local.strftime('%B')} {local.day} at {_clock(local)}"


def limit_words(
    explanation: Explanation,
    reset_at: str | float | int | None = None,
    *,
    now: datetime | None = None,
) -> str:
    """Which limit and when it lifts: "your GitHub Copilot limit is reached, it resets at ..."."""
    what = explanation.sentence if explanation.is_limit else "a usage limit is reached"
    when = reset_phrase(reset_at, now=now) or "QUILL cannot tell when it resets"
    return f"{what}, {when}"


def paused_status(
    explanation: Explanation,
    reset_at: str | float | int | None = None,
    *,
    now: datetime | None = None,
) -> str:
    """The status cell while a task is held: "Paused: your plan limit is reached, ..."."""
    return f"Paused: {limit_words(explanation, reset_at, now=now)}."


def paused_sentence(
    explanation: Explanation,
    reset_at: str | float | int | None = None,
    *,
    now: datetime | None = None,
) -> str:
    """What is said when a task is held at a limit, and what happens next (#2617)."""
    words = limit_words(explanation, reset_at, now=now)
    return (
        f"{words[0].upper()}{words[1:]}. Nothing was sent again; choose Resume when you "
        "want the task to carry on, or Stop to end it."
    )


@dataclass(frozen=True, slots=True)
class Settled:
    """How a finished harness result reads: its status, and what is said about it."""

    status: str  # "completed" | "cancelled" | "error" | "declined" | "paused"
    said: str = ""  # the plain sentence and remedy, spoken after the summary
    detail: str = ""  # the raw words, one transcript line below, never spoken
    layer: Layer | None = None
    status_text: str = ""  # the status cell's words while paused
    code: str = ""  # the error code it was filed under, for the diagnostic bundle


def settle(
    status: str,
    error: str = "",
    code: str = "",
    final_text: str = "",
    *,
    acted: bool,
    reset_at: str = "",
) -> Settled:
    """Turn a harness result into what the task window shows (#2612, #2617).

    A failure becomes its layer's sentence, with the raw words kept as detail;
    a limit becomes a pause; a content refusal, an empty completion or a
    refusing reply from a task that did nothing becomes a decline. Nothing here
    retries or resubmits anything.
    """
    if status == "error":
        found = explain(error, code)
        if found.layer is Layer.DECLINED:
            return Settled("declined", found.spoken, found.detail, found.layer, code=found.code)
        if found.is_limit:
            return Settled(
                "paused",
                paused_sentence(found, reset_at),
                found.detail,
                found.layer,
                paused_status(found, reset_at),
                found.code,
            )
        return Settled("error", found.spoken, found.detail, found.layer, code=found.code)
    if status == "completed" and is_declined_reply(final_text, acted=acted):
        said = f"{DECLINED_SENTENCE} {DECLINED_REMEDY}"
        return Settled("declined", said, "", Layer.DECLINED)
    return Settled(status)
