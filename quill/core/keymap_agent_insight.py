"""The chords for seeing what an AI task is doing, shared by both editors.

QUILL Lite's chords are QUILL's (rule 2). Measured on 2026-12-25 against
``DEFAULT_KEYMAP``, ``DEFAULT_ALIASES`` and QUILL Lite's command table:
Alt+Shift+1 to Alt+Shift+8 are free in both editors, are not AltGr, and are
nothing in Word. Each takes the digit of the Ctrl chord it sits beside.
"""


def default_bindings() -> dict[str, str]:
    """One row a command; ``quill/core/lite/commands_ai.py`` carries the same keys."""
    return {
        # What Shapes the AI (#2538), beside Choose Your AI on Ctrl+4.
        "tools.ai_what_shapes": "Alt+Shift+4",
        # Answer Waiting Request (#2576), beside Do a Document Task on Ctrl+3:
        # the task is what is waiting. Agent Activity takes 7, the last of the
        # row before Turn Status.
        "tools.ai_answer_waiting": "Alt+Shift+3",
        "tools.ai_agent_activity": "Alt+Shift+7",
        # Turn Status (#2607): the last of the row.
        "tools.ai_turn_status": "Alt+Shift+8",
    }
