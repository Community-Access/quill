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
    }
