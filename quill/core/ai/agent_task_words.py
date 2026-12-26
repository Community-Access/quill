"""What the agent window says (codex.md 5.2, 5.3, 6.2): its status line and sentences.

The window (:mod:`quill.ui.agent_window`) composes none of its own, so QUILL and
QUILL Lite cannot word the same moment two ways (rule 10) and a test can read
the words without a window. Everything is text (decision 13).

**Spoken outcomes only (GATE-13).** The status line and the transcript change
silently; the app speaks only what it alone knows -- a task's closing summary,
a task that could not start -- through the announcement service, so it is
brailled too (GATE-BRAILLE). Opening the window and the approval question are
said by the reader, never by the app.

wx-free and strict-typed.
"""

from __future__ import annotations

from quill.core.ai.connection_caps import CHATGPT, CODEX, COPILOT, OWN_KEY

__all__ = [
    "ALREADY_ASKING",
    "APPROVAL_TITLE",
    "ASK_FIRST_DONE",
    "GRANTS_STATUS",
    "HOLD_ENDED",
    "NOTHING_TO_RESUME",
    "RESUMED",
    "details_line",
    "task_grant_note",
    "NO_ENGINE",
    "STOPPING",
    "TITLE",
    "WORKING",
    "engine_name",
    "form_declined",
    "no_engine",
    "status_line",
    "transcript_line",
]

TITLE = "Do a Document Task"
APPROVAL_TITLE = "Allow This Step?"

_USING: dict[str, str] = {
    COPILOT: "Using GitHub Copilot",
    CODEX: "Using Codex on your ChatGPT plan",
    OWN_KEY: "Using your selected AI",
    # Only under the hidden live-check switch (quill/core/ai/chatgpt_tasks_live.py).
    CHATGPT: "Using your ChatGPT plan",
}

WORKING = "Working."

# -- broader approval modes (#2578): named when on, shown all turn, one step back -- #
GRANTS_STATUS = "Some steps allowed for this task"
ASK_FIRST_DONE = "Asking first again. Every step that changes something asks before it happens."
ALREADY_ASKING = "Every step already asks first."

# -- the approval contract (#2541, quill/ui/agent_approval.py) --------------------- #
APPROVAL_ENTER_HINT = "Tab to Allow once or Don't allow. Escape answers later."
QUESTION_WAITING_STATUS = "Waiting for your answer."
QUESTION_KEPT = (
    "Not answered. Nothing was allowed or refused, and the task is waiting. Choose "
    "Answer Question when you are ready, or Stop to end the task."
)
NO_QUESTION_WAITING = "No question is waiting for an answer."

# -- a task held at a provider's limit (#2617) ------------------------------------ #
RESUMED = "Resumed at your request, from where the task paused."
NOTHING_TO_RESUME = "There is no paused task to resume."
HOLD_ENDED = "Stopped. The paused task will not resume."
STOPPING = "Stopping."
#: A follow-up typed as the task stopped or ended: never applied, never lost (#2622).
NOT_SENT = (
    "The task had already stopped, so that was not sent. It is still in the Instruction field."
)
#: No key is named: a key can be rebound, and the two editors differ (#2591).
NO_ENGINE = "Document tasks need an AI connection that can run tasks. Choose one in Choose Your AI."


def no_engine(choose_key: str = "") -> str:
    """Why a task could not start, naming the command to use and never its key (#2591).

    *choose_key* is accepted for the callers that still pass one and is not
    spoken: the menu row and F1 say the key, and they follow a rebinding.
    """
    del choose_key
    return "Agent tasks need an AI connection that can run tasks. Choose one in Choose Your AI."


def status_line(connection: str, state: str = "") -> str:
    """The status line: "Using GitHub Copilot", then what is happening, if anything."""
    using = _USING.get(connection, "No engine")
    return f"{using}. {state}".strip() if state else using


def transcript_line(who: str, text: str) -> str:
    """One turn of the transcript: "You: ..." or "GitHub Copilot: ..."."""
    return f"{who}: {text.strip()}"


def engine_name(connection: str) -> str:
    """Who speaks in the transcript for *connection*."""
    if connection == CODEX:
        return "Codex"
    if connection == OWN_KEY:
        return "Your selected AI"
    if connection == CHATGPT:
        return "ChatGPT"
    return "GitHub Copilot"


def form_declined(engine: str) -> str:
    """An engine asked with a form QUILL has no accessible window for yet (#2546).

    Written to the transcript and spoken once a turn (worth knowing). It names
    who asked, what happened and that the task goes on; the engine's own name
    for the request stays in the activity log, never in speech.
    """
    who = engine.strip() or "The engine"
    return (
        f"{who} asked a question with a form QUILL cannot show yet. "
        "QUILL declined it, and the task goes on without that answer."
    )


def task_grant_note(summary: str) -> str:
    """The transcript's record of "Allow for this task", naming its scope (#2578)."""
    what = summary.strip().rstrip(".")
    return (
        f"Allowed for this task: {what}. Steps like this one now run without asking "
        "until this task ends; the next task asks afresh. Ask First puts it back now."
    )


def details_line(detail: str) -> str:
    """A failure's raw words, one line below its plain sentence, never spoken (#2612)."""
    return f"Details: {detail.strip()}"
