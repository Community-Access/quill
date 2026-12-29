"""The optional Inkwell key: one key, then a letter (IW-CMD-1).

Inkwell's system-wide keys each cost a chord nobody else may use, and the
family is running out of chords. The Inkwell key is one key -- any key or
chord, chosen in Preferences, Keys, and none until then -- after which a
single letter runs a command: ``L`` the clipboard history, ``S`` spell the
selection, ``E`` symbols and emoji, and so on (:data:`PREFIX_COMMANDS`).

The behaviour, decided by the owner on 2026-12-28:

* pressing the Inkwell key says "Inkwell";
* if no letter follows within :data:`TIMEOUT_MS`, a short "cancelled" tone;
* pressing the Inkwell key twice types the key itself;
* F1, or H, after it lists the letters; Escape cancels;
* the letters can be changed, and are listed in the keyboard reference.

:class:`PrefixSession` is that state machine, with no timers and no keys of its
own, so every rule is tested without Windows. wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

__all__ = [
    "ALWAYS_HELP",
    "CANCEL_KEY",
    "PREFIX_COMMANDS",
    "TIMEOUT_MS",
    "PrefixCommand",
    "PrefixSession",
    "grave_warning",
    "letter_problem",
    "letters_sentence",
    "prefix_key_problem",
    "resolved_letters",
]

#: How long the Inkwell key waits for a letter.
TIMEOUT_MS = 3000
#: Always lists the letters, whatever H has been changed to.
ALWAYS_HELP = "F1"
#: Always cancels.
CANCEL_KEY = "Escape"


@dataclass(frozen=True, slots=True)
class PrefixCommand:
    command_id: str
    #: The key after the Inkwell key: a letter, a digit, F2 to F12 or Delete.
    key: str
    title: str
    #: The frame method that runs it; for a clip slot, ``paste_slot:<n>``.
    handler: str


def _slots() -> tuple[PrefixCommand, ...]:
    rows = [PrefixCommand("slot_1", "1", "Paste clip slot 1", "paste_slot:1")]
    rows.extend(
        PrefixCommand(f"slot_{n}", f"F{n}", f"Paste clip slot {n}", f"paste_slot:{n}")
        for n in range(2, 13)
    )
    return tuple(rows)


#: Every command after the Inkwell key, with its default key, in listing order.
#: L, T, X, Z, S, D, E, C and H are the defaults the plan named (parity.md 9.6);
#: F1 lists the letters (owner, 2026-12-28), so clip slot 1 is on 1.
PREFIX_COMMANDS: tuple[PrefixCommand, ...] = (
    PrefixCommand("help", "H", "List these letters", "say_prefix_letters"),
    PrefixCommand("list", "L", "Clipboard History", "open_clipboard_history"),
    PrefixCommand("plain_text", "T", "Make the clipboard plain text", "clipboard_as_plain_text"),
    PrefixCommand("speak_clipboard", "X", "Speak the clipboard", "speak_clipboard"),
    PrefixCommand("clear_clipboard", "Z", "Clear the clipboard", "clear_clipboard"),
    PrefixCommand("spell", "S", "Spell check the selection", "spell_check_selection"),
    PrefixCommand("define", "D", "Spell and define the word", "look_up_word"),
    PrefixCommand("emoji", "E", "Symbols and emoji", "open_symbol_picker"),
    PrefixCommand("alt_code", "C", "Insert by Alt code", "open_alt_code"),
    PrefixCommand("case", "U", "Change case of the selection", "change_selection_case"),
    PrefixCommand("count", "W", "Count the selection", "count_selection"),
    PrefixCommand("mark_start", "B", "Mark the start of a selection", "mark_selection_start"),
    PrefixCommand("mark_end", "N", "Mark the end of a selection", "mark_selection_end"),
    PrefixCommand("copy_marked", "Y", "Copy the marked text", "copy_marked_text"),
    PrefixCommand("append_marked", "P", "Append the marked text", "append_marked_text"),
    PrefixCommand("delete_marked", "Delete", "Delete the marked text", "delete_marked_text"),
    PrefixCommand("table", "G", "Table Capture", "capture_table"),
    PrefixCommand("ai", "I", "AI on the selection", "ai_on_selection"),
    PrefixCommand("prompt", "R", "Run a saved prompt", "run_saved_prompt"),
    PrefixCommand("quick_note", "Q", "Quick Note", "open_quick_note"),
    PrefixCommand("program_note", "F", "Note for this program", "show_program_note"),
    PrefixCommand("ask_how", "A", "Ask Inkwell how to", "ask_inkwell_how"),
    PrefixCommand("last_said", "V", "Copy the last announcement", "copy_last_announcement"),
    *_slots(),
)

_BY_ID = {command.command_id: command for command in PREFIX_COMMANDS}

#: Keys that may follow the Inkwell key: letters, digits, F2 to F12, Delete.
_NAMED = frozenset({"Delete"} | {f"F{n}" for n in range(2, 13)})


def normalised_key(key: str) -> str:
    """ "l" -> "L", "f2" -> "F2", "delete" -> "Delete"; anything else as typed."""
    text = key.strip()
    if len(text) == 1:
        return text.upper()
    for name in _NAMED | {ALWAYS_HELP, CANCEL_KEY}:
        if text.casefold() == name.casefold():
            return name
    return text


def resolved_letters(overrides: Mapping[str, str] | None = None) -> dict[str, PrefixCommand]:
    """``{key: command}`` with somebody's changes applied over the defaults.

    A changed key that is unusable, or that two commands now share, leaves the
    commands involved on their defaults, so a bad file never loses a command.
    """
    chosen = {c.command_id: c.key for c in PREFIX_COMMANDS}
    for command_id, key in (overrides or {}).items():
        if command_id in chosen and not _key_shape_problem(normalised_key(key)):
            chosen[command_id] = normalised_key(key)
    counts: dict[str, int] = {}
    for key in chosen.values():
        counts[key] = counts.get(key, 0) + 1
    table: dict[str, PrefixCommand] = {}
    for command in PREFIX_COMMANDS:
        key = chosen[command.command_id]
        if counts[key] > 1:
            key = command.key
        table[key] = PrefixCommand(command.command_id, key, command.title, command.handler)
    if len(table) != len(PREFIX_COMMANDS):  # a clash with a default: all defaults
        return {c.key: c for c in PREFIX_COMMANDS}
    return table


def _key_shape_problem(key: str) -> str:
    if key in (ALWAYS_HELP, CANCEL_KEY):
        return f"{key} is kept for {'the list of letters' if key == ALWAYS_HELP else 'Cancel'}."
    if key in _NAMED:
        return ""
    if len(key) == 1 and key.isascii() and key.isalnum():
        return ""
    return "Use a letter, a digit, F2 to F12, or Delete."


def letter_problem(command_id: str, key: str, table: Mapping[str, PrefixCommand]) -> str:
    """Why *key* cannot follow the Inkwell key for *command_id*, or ""."""
    key = normalised_key(key)
    problem = _key_shape_problem(key)
    if problem:
        return problem
    other = table.get(key)
    if other is not None and other.command_id != command_id:
        return f"{key} is already {other.title}."
    return ""


def letters_sentence(table: Mapping[str, PrefixCommand]) -> str:
    """What F1 or H after the Inkwell key says: every letter, in the listed order."""
    rows = sorted(table.values(), key=lambda c: list(_BY_ID).index(c.command_id))
    slots = [c for c in rows if c.command_id.startswith("slot_")]
    parts = [f"{c.key} {c.title}" for c in rows if not c.command_id.startswith("slot_")]
    if slots:
        parts.append(f"{slots[0].key} and {', '.join(c.key for c in slots[1:])} paste clip slots")
    return "Inkwell key letters: " + "; ".join(parts) + ". Escape cancels."


_TYPING_KEYS = frozenset({"SPACE", "ENTER", "TAB", "ESC", "ESCAPE", "BACK", "BACKSPACE"})


def prefix_key_problem(chord: str) -> str:
    """Why *chord* cannot be the Inkwell key, or "" (``""`` itself means none).

    Any key or chord the system can register, except a bare letter, digit,
    Space, Enter, Tab, Escape or Backspace, which you type all the time. A bare
    punctuation key such as the grave accent is fine: pressing the Inkwell key
    twice types it.
    """
    text = chord.strip()
    if not text:
        return ""
    parts = [p.strip() for p in text.split("+") if p.strip()]
    if not parts:
        return "Type a key, such as F12 or the grave accent, or a combination."
    *mods, key = parts
    bad = [m for m in mods if m.lower() not in ("ctrl", "alt", "shift")]
    if bad:
        return f"{bad[0]} cannot be part of the Inkwell key. Use Ctrl, Alt or Shift."
    if not mods and (len(key) == 1 and key.isalnum() or key.upper() in _TYPING_KEYS):
        return (
            f"{key} on its own is a key you type with. Choose a punctuation key, "
            "a function key or a combination."
        )
    return ""


def grave_warning(chord: str, *, reader_suite_running: bool) -> str:
    """The warning when the grave accent is chosen while a reader suite may want it.

    Some screen-reader add-on suites use the grave accent as their own command
    key, as Inkwell's does; with both running, the two want the same key.
    """
    key = chord.strip().split("+")[-1].strip()
    if key not in ("`", "Grave") or not reader_suite_running:
        return ""
    return (
        "A screen-reader add-on suite that uses the grave accent as its own command "
        "key may be running. If it is, both programs want the same key, and whichever "
        "registered it first wins. Keep the grave accent only if that suite does not use it."
    )


class PrefixSession:
    """The Inkwell key's state: waiting for a letter, or not.

    :meth:`press_prefix` answers ``"arm"`` (say "Inkwell" and wait) or
    ``"type_key"`` (the second press: type the key itself). :meth:`key` answers
    the command, ``"help"`` or ``"cancel"``, or ``"unknown"`` for a key no
    command has; every answer but ``"unknown"`` disarms. :meth:`timeout` is the
    timer running out, True when it cancelled something.
    """

    def __init__(self, table: Mapping[str, PrefixCommand] | None = None) -> None:
        self.table: dict[str, PrefixCommand] = dict(table or resolved_letters())
        self.armed = False

    def press_prefix(self) -> str:
        if self.armed:
            self.armed = False
            return "type_key"
        self.armed = True
        return "arm"

    def key(self, name: str) -> tuple[str, PrefixCommand | None]:
        key = normalised_key(name)
        if not self.armed:
            return "unknown", None
        if key == CANCEL_KEY:
            self.armed = False
            return "cancel", None
        if key == ALWAYS_HELP:
            self.armed = False
            return "help", None
        command = self.table.get(key)
        if command is None:
            return "unknown", None
        self.armed = False
        if command.command_id == "help":
            return "help", command
        return "command", command

    def timeout(self) -> bool:
        if not self.armed:
            return False
        self.armed = False
        return True
