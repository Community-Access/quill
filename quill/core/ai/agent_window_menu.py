"""The agent task window's own menus: every row's label, and its keyboard route.

The task window (Do a Document Task, Ctrl+3 in both editors, and the app and
project tasks built on it) has a menu bar of its own: **View**, and **Task**
when Plan First is offered. Its rows are appended by half a dozen modules --
the look chooser, origin navigation, voice, learning, brief and recap, the idle
return and Minimize -- so the labels live here, once, where one gate
(``tests/unit/ui/test_menu_accelerators.py``) can hold them to the house rule:
every enabled item shows a way to reach it from the keyboard, and no two items
claim the same key.

**The two top-level menus have no access key, on purpose.** In a task window
Alt+V is Agent Activity's button, and Alt+T is Stop; F10 reaches the menu bar,
and then every row below answers to its own letter, unique within its menu.

**Why most rows carry a letter and no chord** (rule 8's written reason). The
rows that had a chord keep it (Agent Look, Accessible View, Accessibility
Help). For the rest, a chord was measured on 2026-12-27 against QUILL's keymap
and aliases, QUILL Lite's command table, both editors' numbered menu rows and
every system-wide key in the family, and against the task window's own keys
(F1, F6, Shift+F6, Ctrl+R, Ctrl+F9, Alt+F1, Alt+F2, Ctrl+Shift+L, the button
mnemonics and the editor's insight keys it borrows). No plain chord is free in
all three that is fit to hand out: every letter, digit and function-key chord
is taken in an editor; Ctrl+Alt with a digit or ``;``, ``'``, ``[``, ``]`` or
``\\`` is AltGr, and would take characters away from people typing in the
instruction on German, French, Spanish, Polish and Nordic keyboards
(``keymap_agent_insight.py`` measured the same thing two days earlier);
Ctrl+Alt+F4 and Alt+Shift+F4 are one missed key from Alt+F4, which closes the
window and stops a running task (rule 4); Insert chords belong to the screen
reader; and Shift+F12, the last one free in both editors, is QUILL Scan's
Repeat Last Message everywhere in the family (rule 2). A leader chord cannot
be bound in a task window at all (an accelerator holds one key press). So these
rows are reached as F10, Down Arrow to open View (Right Arrow first for Task),
then the row's letter -- three or four key presses, nothing held down -- which
rule 9 accepts for commands used a few times in a task rather than on every
turn.

wx-free.
"""

from __future__ import annotations

from collections.abc import Iterable

__all__ = [
    "ACCESSIBILITY_HELP",
    "ACCESSIBLE_VIEW",
    "AGENT_LOOK",
    "BRIEF_ME",
    "END_VOICE_CONVERSATION",
    "GO_TO_ORIGIN",
    "LEARNING_PRESETS",
    "LOOK_ROUTE",
    "MINIMIZE_TASK",
    "NO_CHORD_REASON",
    "PAUSE_VOICE_CONVERSATION",
    "PLAN_FIRST",
    "PRACTICE_MENU",
    "RELEASE_SEND",
    "RETURN_TO_IDLE_TASK",
    "REVIEW_PLAN",
    "REVIEW_RECAP",
    "SAVE_RECAP",
    "START_VOICE_CONVERSATION",
    "VIEW_ROWS",
    "VOICE_CONTROLS",
    "WHY_DID_IT",
    "practice_labels",
    "with_key",
]

# -- View ------------------------------------------------------------------------ #
#: L, V and H: the three rows the views host builds first, with their chords.
AGENT_LOOK = "Agent &Look..."
ACCESSIBLE_VIEW = "Accessible &View"
ACCESSIBILITY_HELP = "Accessibility &Help"
#: G: back to the document the task was opened from (Workbench look, when idle).
GO_TO_ORIGIN = "&Go to Originating Editor"
#: C: shows or hides the optional local voice controls.
VOICE_CONTROLS = "Agent voice &controls..."
#: P: the learning presets.
LEARNING_PRESETS = "Agent learning &presets..."
#: W: the recorded reason for the selected step.
WHY_DID_IT = "&Why did it do that? (recorded step)..."
#: A: the submenu of practice documents, one row a look.
PRACTICE_MENU = "Pr&actice an Agent Look"
#: B, R and S: brief and recap.
BRIEF_ME = "&Brief me: open agent conversations"
REVIEW_RECAP = "&Review this conversation recap..."
SAVE_RECAP = "&Save this recap as local WAV..."
#: T, U, N and X: continuous voice, held until it is released
#: (``agent_voice_turns.AUTOMATIC_VOICE_RELEASED``) and then only in an AI
#: Conversation; lettered now so releasing it cannot share a letter.
START_VOICE_CONVERSATION = "S&tart voice conversation..."
PAUSE_VOICE_CONVERSATION = "Pa&use or resume voice conversation"
END_VOICE_CONVERSATION = "E&nd voice conversation"
RELEASE_SEND = "Send ordinary te&xt on key release"
#: O and M: the owner's other idle tasks, and keeping this one running out of the way.
RETURN_TO_IDLE_TASK = "Return to &Open Idle Task..."
MINIMIZE_TASK = "&Minimize Task (Keep Running)"

#: Every View row this module names, in the order a task window builds them.
#: The gate reads it to prove the letters are unique even for rows a given
#: window does not build.
VIEW_ROWS: tuple[str, ...] = (
    AGENT_LOOK,
    ACCESSIBLE_VIEW,
    ACCESSIBILITY_HELP,
    GO_TO_ORIGIN,
    VOICE_CONTROLS,
    LEARNING_PRESETS,
    WHY_DID_IT,
    PRACTICE_MENU,
    BRIEF_ME,
    REVIEW_RECAP,
    SAVE_RECAP,
    START_VOICE_CONVERSATION,
    PAUSE_VOICE_CONVERSATION,
    END_VOICE_CONVERSATION,
    RELEASE_SEND,
    RETURN_TO_IDLE_TASK,
    MINIMIZE_TASK,
)

# -- Task ------------------------------------------------------------------------ #
PLAN_FIRST = "&Plan First"
REVIEW_PLAN = "&Review Plan..."

#: Agent Look's route in Accessibility Help (Alt+F1) when its chord gave way.
LOOK_ROUTE = " F10, Down Arrow, L opens Agent Look."

#: Rule 8's reason, in one sentence, for a row with a letter and no chord.
NO_CHORD_REASON = (
    "No plain chord is free in the task window, QUILL and QUILL Lite that is not "
    "AltGr, the screen reader's, one key from Alt+F4 or another app's; F10, Down "
    "Arrow and the row's letter reach it."
)


def with_key(label: str, chord: str) -> str:
    """*label* with *chord* after a tab, as wx shows an accelerator; *label* if none."""
    return f"{label}\t{chord}" if chord else label


def practice_labels(looks: Iterable[str]) -> list[str]:
    """One "Practice <look>..." row a look, each on a letter of the look's name
    that no earlier row has -- Classic is C, so Changes is h."""
    taken: set[str] = set()
    labels: list[str] = []
    for look in looks:
        index = next(
            (i for i, char in enumerate(look) if char.isalnum() and char.lower() not in taken),
            -1,
        )
        if index < 0:
            labels.append(f"Practice {look}...")
            continue
        taken.add(look[index].lower())
        labels.append(f"Practice {look[:index]}&{look[index:]}...")
    return labels
