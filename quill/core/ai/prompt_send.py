"""What Enter does in an AI prompt box: safe prompt submission (#2549).

Every box a person types a prompt into -- the AI Conversation window, Ask, Ask
Aside, Do a Document Task, Do a Project Task and an app's own task -- follows
the rules here, in both editors. The window only asks :func:`decide` which key
does what; nothing about it is decided twice.

**One setting, two modes** (``ai_prompt_send_key``, the same stored field in
QUILL's Settings and QUILL Lite's Preferences):

* **Enter sends** (the default, the owner's choice of 2026-12-25).
* **Control+Enter sends**, and Enter makes a new line.

**Rules that hold in either mode**, so nobody has to remember which mode they
are in:

* **Control+Enter always sends.**
* **Shift+Enter always makes a new line.**
* **Enter, or Control+Enter, in an empty box does nothing**, silently: there is
  nothing to send, and a key that does nothing new says nothing new.
* **Pasting never sends.** Only a key press sends; text with line breaks pasted
  into the box stays there, line breaks and all, until a send key is pressed.
* **Control+Shift+Enter steers** a running task, where a window can steer.
* While a task is running, sending **queues** the message as before
  (:mod:`quill.ui.agent_window_queue`); these rules decide only *whether* a
  key sends, never what sending does.

**The one rule that looks at what is typed** (Enter-sends mode only): while
the cursor is **inside a code block that is still open** -- a line of three or
more backticks (or tildes) above it with no closing line yet -- Enter makes a
new line instead of sending, because a person typing code means the line break.
Once the block is closed with its own fence line, Enter sends again. Only the
text *before* the cursor is read, so where the cursor is decides, and the rule
can be predicted from what is on the screen. The first time the rule makes a
new line in a run of the app, the window says why, once
(:data:`FENCE_FIRST_TIME`).

There is deliberately no other "smart" rule: no guessing from a prompt's
length, its punctuation or how fast it was typed. A rule a person cannot
predict is a bug.

wx-free and strict-typed.
"""

from __future__ import annotations

import re
from typing import Any

__all__ = [
    "CTRL_ENTER",
    "DEFAULT_MODE",
    "ENTER",
    "FENCE_FIRST_TIME",
    "FENCE_NEW_LINE",
    "MODES",
    "NEW_LINE",
    "NOTHING",
    "SEND",
    "SEND_KEY_HELP",
    "SEND_KEY_LABELS",
    "SEND_KEY_TITLE",
    "SETTING",
    "STEER",
    "TOGGLE_LABEL",
    "decide",
    "field_help",
    "in_open_code_block",
    "normalize_mode",
    "send_key_name",
]

#: The settings field both editors store the mode in.
SETTING = "ai_prompt_send_key"

ENTER = "enter"
CTRL_ENTER = "ctrl_enter"
MODES: tuple[str, ...] = (ENTER, CTRL_ENTER)
DEFAULT_MODE = ENTER

#: What each mode is called in a chooser; never retyped elsewhere.
SEND_KEY_LABELS: dict[str, str] = {
    ENTER: "Enter sends; Shift+Enter makes a new line",
    CTRL_ENTER: "Control+Enter sends; Enter makes a new line",
}
SEND_KEY_TITLE = "Key that sends an AI prompt"
SEND_KEY_HELP = (
    "Which key sends what you type in an AI prompt box: the AI Conversation window, "
    "Ask, Ask Aside and the AI task windows. Enter sends is the default; Shift+Enter "
    "then makes a new line, and inside a code block you have opened with three "
    "backticks Enter makes a new line until the block is closed. With Control+Enter "
    "sends, Enter always makes a new line. In both, Control+Enter always sends, "
    "pasting never sends, and an empty box sends nothing."
)
#: The check box in every prompt window that switches the same setting.
TOGGLE_LABEL = "Enter makes a new line; Control+Enter sends"

#: What :func:`decide` answers.
SEND = "send"
NEW_LINE = "new_line"
#: A new line made by the open-code-block rule, which the window may explain once.
FENCE_NEW_LINE = "fence_new_line"
NOTHING = "nothing"
STEER = "steer"

FENCE_FIRST_TIME = (
    "New line, not sent: you are inside a code block. Enter sends again once the "
    "block is closed with three backticks. Control Enter sends now."
)

_FENCE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})(.*)$")


def normalize_mode(value: Any) -> str:
    """A stored value as a mode; anything unknown is the default."""
    text = str(value or "").strip().lower().replace("+", "_").replace("-", "_")
    return text if text in MODES else DEFAULT_MODE


def in_open_code_block(text: str, caret: int) -> bool:
    """Whether position *caret* of *text* is inside a fenced code block not yet closed.

    Only the text before *caret* is read. A fence opens on a line of three or
    more backticks or tildes (up to three spaces in front, anything after);
    it closes on a line of the same character, at least as many of them, and
    nothing else. Backticks inside a line ("use `x`") are not fences.
    """
    before = (text or "")[: max(0, int(caret))].replace("\r\n", "\n")
    marker = ""
    for line in before.split("\n"):
        match = _FENCE.match(line)
        if match is None:
            continue
        fence, rest = match.group(1), match.group(2)
        if not marker:
            if fence[0] == "`" and "`" in rest:
                continue  # an inline code span, not a fence (CommonMark)
            marker = fence
        elif fence[0] == marker[0] and len(fence) >= len(marker) and not rest.strip():
            marker = ""
    return bool(marker)


def decide(
    mode: str,
    text: str,
    caret: int,
    *,
    ctrl: bool,
    shift: bool,
    alt: bool = False,
    can_steer: bool = False,
) -> str | None:
    """What an Enter key press does in a prompt box, or ``None`` when it is not ours.

    *text* is the box's whole text and *caret* the insertion point in it.
    ``None`` leaves the key to whatever else handles it (Alt+Enter, or
    Control+Shift+Enter where the window cannot steer).
    """
    if alt:
        return None
    if ctrl and shift:
        return STEER if can_steer else None
    if shift:
        return NEW_LINE
    empty = not (text or "").strip()
    if ctrl:
        return NOTHING if empty else SEND
    if normalize_mode(mode) == CTRL_ENTER:
        return NEW_LINE
    if empty:
        return NOTHING
    if in_open_code_block(text, caret):
        return FENCE_NEW_LINE
    return SEND


def send_key_name(mode: str) -> str:
    """The key that sends in *mode*, for a sentence built at run time."""
    return "Control+Enter" if normalize_mode(mode) == CTRL_ENTER else "Enter"


def field_help(mode: str, what: str) -> str:
    """The prompt box's F1 sentence for *mode*: *what* the box is for, then its keys."""
    lead = what.strip()
    if lead and lead[-1] not in ".!?":
        lead += "."
    if normalize_mode(mode) == CTRL_ENTER:
        keys = "Control Enter sends it; Enter and Shift Enter make a new line. Pasting never sends."
    else:
        keys = (
            "Enter sends it and Shift Enter makes a new line; inside a code block you "
            "opened with three backticks, Enter makes a new line until the block is "
            "closed. Control Enter always sends, and pasting never sends."
        )
    return f"{lead} {keys}".strip()
