"""Recordings > Process with Auphonic in Quill Converter... (Alt+Shift+Q), issue #2189.

A finished recording -- every marked one, or the selected one -- handed to Quill
Converter's queue through the shared
:func:`quill.core.auphonic_handoff.hand_to_converter`, the same code QUILL
Studio and QUILL Cast run. Nothing is uploaded from here: Quill Converter's own
confirmation asks before every upload, and the sentence said afterwards says so.

The row is on the Recordings menu of the window and on the list's context
menu, and the key works in the list wherever the window is shown (as a page of
the main window and as a dialog there is no Recordings menu to carry it). The
key is the one bound to ``radio.recording_to_auphonic``, so it follows a
rebinding; Alt+Shift+Q by default, Q for Queue.

Marked recordings go in the order the list shows them, which is the order the
Converter's queue keeps -- the track order of a multitrack production (#4014).
"""

from __future__ import annotations

from typing import Any

from quill.core import auphonic_handoff as handoff
from quill.core.radio.recordings_index import STATUS_RECORDING

__all__ = ["COMMAND_ROW", "MENU_TITLE", "add_menu_row", "binding", "is_key", "menu_label", "send"]

#: (command id, title). Literal, because the keyboard reference reads titles
#: from the source (build_keymap_reference); a test holds the id to
#: ``auphonic_handoff.RADIO_COMMAND``.
COMMAND_ROW = ("radio.recording_to_auphonic", "Process with Auphonic in Quill Converter...")

#: A is free on the Recordings menu and on the list's context menu.
MENU_TITLE = "Process with &Auphonic in Quill Converter..."
STILL_RECORDING = "Still recording; it can be sent to Quill Converter once it has finished."
NOTHING_SELECTED = "Select a finished recording to send it to Quill Converter."

_MODIFIERS = {"ctrl", "alt", "shift"}


def binding(dialog: Any) -> str:
    """The key bound to the command: the app's, or the default where there is none."""
    keymap = getattr(getattr(dialog, "_app_host", None), "keymap", None)
    value = keymap.get(handoff.RADIO_COMMAND) if isinstance(keymap, dict) else None
    return handoff.CHORD if value is None else str(value).strip()


def menu_label(dialog: Any) -> str:
    """The row's words with whatever key is bound, or no key when it was cleared."""
    chord = binding(dialog)
    return f"{MENU_TITLE}\t{chord}" if chord else MENU_TITLE


def is_key(dialog: Any, event: Any) -> bool:
    """Whether *event* is the bound key (modifiers plus one letter or digit)."""
    parts = [part.strip() for part in binding(dialog).split("+") if part.strip()]
    if not parts:
        return False
    key, held = parts[-1], {part.lower() for part in parts[:-1]}
    if len(key) != 1 or not key.isalnum() or not held <= _MODIFIERS:
        return False
    return bool(
        event.GetKeyCode() == ord(key.upper())
        and bool(event.ControlDown()) == ("ctrl" in held)
        and bool(event.AltDown()) == ("alt" in held)
        and bool(event.ShiftDown()) == ("shift" in held)
    )


def send(dialog: Any) -> bool:
    """Hand the marked recordings, or the selected one, to Quill Converter."""
    from quill.ui.radio import recordings_split

    paths = recordings_split.targets(dialog)
    if not paths:
        entry = dialog._selected()
        recording = entry is not None and entry.status == STATUS_RECORDING
        dialog._announce(STILL_RECORDING if recording else NOTHING_SELECTED)
        return False
    safe = bool(getattr(dialog._app_host, "_safe_mode", False))
    result = handoff.hand_to_converter(paths, safe_mode=safe)
    dialog._announce(result.message)
    return result.sent


def add_menu_row(dialog: Any, menu: Any) -> None:
    """The Recordings menu's row (the window's own menu bar carries its key)."""
    wx = dialog._wx
    item_id = wx.NewIdRef()
    menu.Append(item_id, menu_label(dialog), handoff.MENU_HELP)
    dialog._win.Bind(wx.EVT_MENU, lambda _e: send(dialog), id=item_id)
    dialog._menu_id_refs.append(item_id)
