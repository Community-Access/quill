"""The clipboard tools' system-wide commands, their names and their keys.

One table, so the Preferences page, the keyboard reference, the clash check
and the hotkey registration all name a command the same way. Command ids are
stable strings (``clipboard.paste_recent_3``); the UI maps each to a handler.

Which commands are live depends on the history being on: paste recent and
paste in order need a history, while the slots, speak, clear and append mode
work with the history off (they touch the clipboard and the Copy Tray only).

Pure and wx-free.
"""

from __future__ import annotations

from quill.core.clipboard_history.config import SLOT_COUNT, ClipboardHistoryConfig
from quill.core.clipboard_history.keys import normalise_chord

__all__ = [
    "COMMAND_LABELS",
    "HISTORY_COMMANDS",
    "command_for_key",
    "key_bindings",
    "recent_command",
    "slot_command",
]

_ORDINALS = ("1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th", "9th", "10th")


def recent_command(position: int) -> str:
    return f"clipboard.paste_recent_{position}"


def slot_command(action: str, number: int) -> str:
    """``clipboard.slot_paste_3`` and the like; *action* is paste, store or speak."""
    return f"clipboard.slot_{action}_{number}"


#: Command id -> the name it is called by everywhere.
COMMAND_LABELS: dict[str, str] = {
    **{
        recent_command(position): f"Paste {_ORDINALS[position - 1]} most recent clipboard entry"
        for position in range(1, 11)
    },
    "clipboard.paste_next_marked": "Paste next marked entry",
    "clipboard.speak": "Speak the clipboard",
    "clipboard.clear": "Clear the clipboard",
    "clipboard.toggle_append": "Append mode",
    **{slot_command("paste", n): f"Paste from clip slot {n}" for n in range(1, SLOT_COUNT + 1)},
    **{slot_command("store", n): f"Store in clip slot {n}" for n in range(1, SLOT_COUNT + 1)},
    **{slot_command("speak", n): f"Speak clip slot {n}" for n in range(1, SLOT_COUNT + 1)},
}

#: Commands that need the history to be on.
HISTORY_COMMANDS = frozenset(
    {recent_command(position) for position in range(1, 11)} | {"clipboard.paste_next_marked"}
)


def key_bindings(config: ClipboardHistoryConfig, *, live_only: bool = True) -> dict[str, str]:
    """Command id -> chord for every command with a key.

    With *live_only*, the history commands are left out while the history is
    off, so their keys are not taken from other programs for nothing.
    """
    bindings: dict[str, str] = {}
    if config.enabled or not live_only:
        for position, chord in enumerate(config.recent_keys, start=1):
            bindings[recent_command(position)] = chord
        bindings["clipboard.paste_next_marked"] = config.paste_next_marked_key
    bindings["clipboard.speak"] = config.speak_clipboard_key
    bindings["clipboard.clear"] = config.clear_clipboard_key
    bindings["clipboard.toggle_append"] = config.append_mode_key
    for action, keys in (
        ("paste", config.slot_paste_keys),
        ("store", config.slot_store_keys),
        ("speak", config.slot_speak_keys),
    ):
        for number, chord in enumerate(keys, start=1):
            bindings[slot_command(action, number)] = chord
    return {command: chord for command, chord in bindings.items() if chord}


def command_for_key(config: ClipboardHistoryConfig, chord: str) -> str:
    """The live command *chord* runs, or ``""``."""
    pressed = normalise_chord(chord)
    if not pressed:
        return ""
    for command, bound in key_bindings(config).items():
        if normalise_chord(bound) == pressed:
            return command
    return ""
