"""What Inkwell's clipboard windows and menus say, and when they can act.

The rules the wx side follows, kept here so they are tested without a window:

* **The history list's keys** (:func:`list_key_action`): Space marks the entry,
  full stop unmarks it and slash clears every mark (IW-CLIP-10).
* **A row** (:func:`row_columns`): where the entry is in the marked order, what
  it is and its first words, where it came from, and whether it is pinned.
* **When the listener runs** (:func:`watcher_wanted`): only while the history
  or append mode is on. Off means the clipboard is not even watched.
* **When Ctrl+V is Inkwell's** (:func:`ctrl_v_wanted`): only during a Paste in
  Order run, or while append mode clears the clipboard after each paste. It is
  given back the moment neither is true.
* **Keys the family already uses** (:func:`family_editor_chords`): QUILL's and
  QUILL Lite's own keymaps. A clipboard key registered system-wide on one of
  them would take it from the editor (QUILL binds Alt+Shift+9 and Alt+Shift+0,
  IW-CLIP-6), so it is not registered, and it is said the same generic way as
  a key another program holds.
* **Why a command cannot act** (:func:`reason_unavailable`), in a few words,
  for a key pressed while its menu row would be dimmed (IW-UI-4).
* **What a history row can do** (:func:`entry_can`): Open Link only on a web
  address, Open Folder only on a file or a path, the text commands not on a
  picture, and nothing that changes an entry on one of Clipman's (IW-CLIP-9,
  IW-CLIP-17). The window enables each button and menu row from it, and a key
  pressed anyway says :func:`entry_refusal`.
* **Clipman's rows beside Inkwell's** (:func:`clipman_rows`): a fresh
  snapshot's entries, less those Inkwell already lists, narrowed by the same
  search.

Pure and wx-free.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from functools import lru_cache

from quill.core.clipboard_history.keys import ANOTHER_PROGRAM, ClashKind, KeyClash
from quill.core.clipboard_history.model import (
    EntryKind,
    HistoryEntry,
    describe,
    folder_target,
    link_target,
    preview_words,
    program_label,
)
from quill.core.clipboard_history.privacy import SkipReason
from quill.core.list_search import SearchTerms

__all__ = [
    "CLIPMAN_MISSING",
    "CLIPMAN_STOPPED",
    "HISTORY_OFF",
    "NO_ENTRY",
    "NO_MARKS",
    "ROW_COLUMNS",
    "SAFE_MODE_OFF",
    "clash_summary",
    "clipman_rows",
    "ctrl_v_wanted",
    "entry_can",
    "entry_refusal",
    "is_clipman_row",
    "family_editor_chords",
    "list_key_action",
    "reason_unavailable",
    "row_columns",
    "skip_note",
    "taken_by_family",
    "watcher_wanted",
]

HISTORY_OFF = "Clipboard history is off. Turn it on in Preferences, on the Clipboard page."
NO_ENTRY = "No entry selected."
NO_MARKS = "Nothing is marked. Space marks the selected entry."
CLIPMAN_MISSING = "Clipman was not found on this computer."
CLIPMAN_STOPPED = "Clipman is not running. Start Clipman first."

#: The history list's columns, in order.
ROW_COLUMNS: tuple[str, ...] = ("Order", "Entry", "From", "Pinned")


def list_key_action(char: str) -> str:
    """``mark``, ``unmark``, ``clear_marks`` or ``""`` for a typed character."""
    return {" ": "mark", ".": "unmark", "/": "clear_marks"}.get(char, "")


def row_columns(entry: HistoryEntry, marked_position: int) -> tuple[str, str, str, str]:
    """The four columns of one history row.

    The order column says "Marked 2" for the second entry marked, so the order
    a Paste in Order run will use is heard while arrowing through the list.
    """
    kind = describe(entry)
    if entry.name:
        words = f"{entry.name}, {kind}"
    elif entry.kind is EntryKind.IMAGE or kind.startswith(("Link:", "Path:", "File:")):
        words = kind
    elif kind.endswith(" files"):
        words = kind
    else:
        words = f"{kind}: {preview_words(entry.text, 12)}"
    source = "Clipman" if entry.origin == "clipman" else _program(entry.source_program)
    return (
        f"Marked {marked_position}" if marked_position else "",
        words,
        source,
        "Pinned" if entry.pinned else "",
    )


def _program(image: str) -> str:
    return program_label(image)


#: The id prefix of a row from Clipman's snapshot, which is shown and never stored.
CLIPMAN_ROW_PREFIX = "clipman:"

CLIPMAN_ROW_ONLY = (
    "That is one of Clipman's entries. Change it in Clipman; Inkwell only reads them."
)
NOT_A_LINK = "That entry is not a web address."
NOT_A_PATH = "That entry is not a file or folder."
PICTURE_NO_TEXT = "That entry is a picture, and this works on text."

#: Commands that change an entry or the marks, which Clipman's rows refuse.
_CHANGES_ENTRY = frozenset({"pin", "name", "delete", "mark", "unmark"})
#: Commands that need the entry's text, which a picture does not have.
_NEEDS_TEXT = frozenset({"mark", "unmark", "abbreviation", "slot", "clipman"})


def is_clipman_row(entry: HistoryEntry) -> bool:
    """Whether *entry* is a row from Clipman's snapshot rather than Inkwell's own."""
    return entry.entry_id.startswith(CLIPMAN_ROW_PREFIX)


def entry_refusal(command: str, entry: HistoryEntry) -> str:
    """Why *command* cannot act on *entry*, or ``""`` when it can."""
    if command in _CHANGES_ENTRY and is_clipman_row(entry):
        return CLIPMAN_ROW_ONLY
    if command == "clipman" and is_clipman_row(entry):
        return "That entry is already in Clipman."
    if command in _NEEDS_TEXT and entry.kind is EntryKind.IMAGE:
        return PICTURE_NO_TEXT
    if command == "open_link" and not link_target(entry):
        return NOT_A_LINK
    if command == "open_folder" and not folder_target(entry):
        return NOT_A_PATH
    return ""


def entry_can(command: str, entry: HistoryEntry | None) -> bool:
    """Whether *command* can act on *entry* (None: nothing is selected)."""
    return entry is not None and not entry_refusal(command, entry)


def clipman_rows(
    rows: Sequence[HistoryEntry], own: Sequence[HistoryEntry], query: str = ""
) -> list[HistoryEntry]:
    """Clipman's rows to show after Inkwell's: not ones Inkwell lists, and matching *query*.

    A copy both apps recorded is the same copy, so it is listed once, as
    Inkwell's (IW-CLIP-18).
    """
    seen = {entry.content_key() for entry in own}
    terms = SearchTerms(query)
    return [
        entry
        for entry in rows
        if entry.content_key() not in seen
        and (not query.strip() or terms.found_in_fields((entry.name, entry.text, "Clipman")))
    ]


def watcher_wanted(history_on: bool, append_on: bool) -> bool:
    """Whether the clipboard listener should run at all."""
    return history_on or append_on


def ctrl_v_wanted(*, sequence_active: bool, append_on: bool, clear_after_paste: bool) -> bool:
    """Whether Inkwell should hold Ctrl+V system-wide right now."""
    return sequence_active or (append_on and clear_after_paste)


@lru_cache(maxsize=1)
def family_editor_chords() -> frozenset[str]:
    """Every chord QUILL's and QUILL Lite's keymaps bind, as chord identities."""
    from quill.core.keymap import DEFAULT_ALIASES, DEFAULT_KEYMAP
    from quill.core.lite.commands import COMMANDS
    from quill.core.lite.keymap import chord_identity, default_aliases

    chords: list[str] = [*DEFAULT_KEYMAP.values(), *DEFAULT_ALIASES.values()]
    chords += [str(row[2]) for row in COMMANDS]
    chords += list(default_aliases().values())
    return frozenset(chord_identity(chord) for chord in chords if str(chord or "").strip())


def taken_by_family(chord: str, family: Iterable[str] | None = None) -> bool:
    """Whether *chord* is one of the family editors' own keys."""
    from quill.core.lite.keymap import chord_identity

    pool = family_editor_chords() if family is None else frozenset(family)
    return bool(chord.strip()) and chord_identity(chord) in pool


def clash_summary(clashes: Sequence[KeyClash]) -> str:
    """One sentence for the keys that were not set, or ``""`` when all were.

    One clash is said whole. Several are counted and named by key, because a
    list of sentences read at the moment the history is turned on is a list
    nobody can act on; the Keys page lists each one.
    """
    if not clashes:
        return ""
    if len(clashes) == 1:
        return clashes[0].sentence[:1].upper() + clashes[0].sentence[1:]
    taken = [c for c in clashes if c.kind is ClashKind.ANOTHER_PROGRAM]
    if len(taken) == len(clashes):
        keys = ", ".join(c.chord for c in clashes)
        return (
            f"{len(clashes)} keys were not set, because {ANOTHER_PROGRAM}: {keys}. "
            "Choose others on the Keys page of Preferences."
        )
    return (
        f"{len(clashes)} clipboard keys were not set. The Keys page of Preferences "
        "says why for each."
    )


#: A copy that was not kept, said only for the cases a person would wonder about.
_SKIP_NOTES: dict[SkipReason, str] = {
    SkipReason.TOO_LARGE: "That copy was too large for the clipboard history, so it was skipped.",
    SkipReason.TOO_MANY_FILES: "That copy held too many files for the history, so it was skipped.",
}


def skip_note(reason: SkipReason | None) -> str:
    """The note the history window shows for a copy it skipped, or ``""``."""
    return _SKIP_NOTES.get(reason, "") if reason is not None else ""


#: Every clipboard command, in Safe Mode.
SAFE_MODE_OFF = "Safe Mode is on, so the clipboard tools are off."


def reason_unavailable(
    command: str,
    *,
    history_on: bool,
    has_entry: bool = True,
    has_marks: bool = True,
    clipman_installed: bool = True,
    clipman_running: bool = True,
    paste_in_order_active: bool = False,
    clipman_entries: bool = True,
    safe_mode: bool = False,
) -> str:
    """Why *command* cannot act now, or ``""`` when it can.

    *command* is a short name: ``history``, ``entry``, ``marks``, ``stop``,
    ``clipman_show``, ``clipman_send``, ``clipman_import``, ``clipman_pause``,
    ``clipman_entries``, ``always``.
    """
    if safe_mode and command != "always":
        return SAFE_MODE_OFF
    if command in ("history", "entry", "marks") and not history_on:
        return HISTORY_OFF
    if command == "entry" and not has_entry:
        return NO_ENTRY
    if command == "marks" and not has_marks:
        return NO_MARKS
    if command == "stop" and not paste_in_order_active:
        return "Paste in Order is not running."
    if command.startswith("clipman_") and command != "clipman_entries":
        if not clipman_installed:
            return CLIPMAN_MISSING
        if command == "clipman_show" and not clipman_running:
            return CLIPMAN_STOPPED
    if command == "clipman_entries" and not clipman_entries:
        return (
            "There are no Clipman entries on the clipboard. Select entries in Clipman "
            "and copy them first."
        )
    return ""
