"""Edit menu keys that a text field also owns: Delete, Shift+Delete, Ctrl+Z, Enter.

A menu accelerator belongs to the whole window, so Edit > Trash's Delete,
Edit > Restore's Shift+Delete and Edit > Undo's Ctrl+Z can reach their menu
rows while the search box has focus -- and Delete pressed to remove a letter of
a search trashed the selected bookmark, and Ctrl+Z pressed to take back typing
undid a bookmark change instead. Whenever one of those keys arrives while a text
field has focus, the field gets what the key means there: Delete removes the
selection or the next character, Shift+Delete cuts, Ctrl+Z undoes the typing.
A read-only field does nothing at all; the bookmark is never touched.

Only the *key* is redirected. The same row chosen from the opened Edit menu,
or from the Command Palette, still does what its label says: a menu choice is
told apart by the menu having just closed (wx sends ``EVT_MENU_CLOSE`` before
the chosen row's ``EVT_MENU``; an accelerator opens and closes nothing), and
the palette calls a handler with no event at all.

Edit > Open's Enter is the same story with a different cure. Pressed in the
search box it opened whichever bookmark happened to be selected in the list;
now Enter opens a bookmark only when the bookmark list has focus (and a
sidebar row when the sidebar has). In the search box it takes you to the
results -- the first one selected, or the spoken count when there are none --
on the AI line it opens Choose Your AI, as that line promises, and on a button
it presses the button. Anywhere else it does nothing. :func:`open_selected`.

Beacon binds no other key that a text field edits with: no Backspace, Ctrl+A,
Ctrl+Y, Ctrl+X/C/V, Home or End, and F2 is the lists' own key, not a menu
accelerator. ``tests/unit/apps/beacon/test_edit_keys.py`` pins that list
against the real menu bar, so a new collision fails there first.
"""

from __future__ import annotations

import time
from typing import Any

import wx

from quill.apps.beacon import list_keys

#: How soon after a menu closes its chosen row's command arrives. An accelerator
#: pressed this soon after closing some other menu is the only thing misread.
_MENU_CHOICE_WINDOW_S = 0.5

#: The menu keys that are also editing keys in a text field (what the test pins).
TEXT_KEYS = ("Delete", "Shift+Delete", "Ctrl+Z")


def install(frame: Any) -> None:
    """Note when any of the frame's menus closes, to tell a menu choice from a key."""

    def on_close(event: Any) -> None:
        frame._edit_keys_menu_closed_at = time.monotonic()
        event.Skip()

    frame.Bind(wx.EVT_MENU_CLOSE, on_close)


def from_menu(frame: Any) -> bool:
    """True when the command was chosen from an opened menu a moment ago."""
    closed = getattr(frame, "_edit_keys_menu_closed_at", None)
    return closed is not None and time.monotonic() - closed < _MENU_CHOICE_WINDOW_S


def by_key(frame: Any, event: Any) -> bool:
    """True when the command came from its accelerator key (not the menu, not the palette)."""
    return isinstance(event, wx.CommandEvent) and not from_menu(frame)


def focused_text() -> Any:
    """The text field with the keyboard focus, or None."""
    focus = list_keys.focused()
    if isinstance(focus, (wx.TextEntry, wx.SearchCtrl)):
        return focus
    return None


def delete_forward(control: Any) -> None:
    """What Delete does in a field: remove the selection, else the next character."""
    start, end = control.GetSelection()
    if start == end:
        if start >= control.GetLastPosition():
            return
        end = start + 1
        # wxMSW counts UTF-16 units: a character outside the BMP is two of them.
        if wx.Platform == "__WXMSW__" and end < control.GetLastPosition():
            pair = control.GetRange(start, end + 1)
            if len(pair) == 1 and ord(pair) > 0xFFFF:
                end += 1
    control.Remove(start, end)


def _delete(control: Any) -> None:
    if control.IsEditable():
        delete_forward(control)


def _cut(control: Any) -> None:
    if control.CanCut():
        control.Cut()


def _undo(control: Any) -> None:
    if control.CanUndo():
        control.Undo()


_ACTIONS = {"Delete": _delete, "Shift+Delete": _cut, "Ctrl+Z": _undo}


def text_takes(frame: Any, event: Any, key: str) -> bool:
    """If *key* was pressed in a text field, do what it means there and return True."""
    if not by_key(frame, event):
        return False
    control = focused_text()
    if control is None:
        return False
    _ACTIONS[key](control)
    return True


# -- the three Edit menu commands --------------------------------------------------


def trash(frame: Any, event: Any) -> None:
    """Edit > Trash (Delete): a text field's Delete, a collection's or trail's on the
    sidebar, else the selected bookmark to the trash."""
    if text_takes(frame, event, "Delete"):
        return
    if by_key(frame, event) and list_keys.focused() is frame.dest_list:
        frame._on_sidebar_delete()  # Delete on the sidebar: the collection or trail
        return
    b = frame._selected_beacon()
    if b:
        frame.store.trash(b.beacon_id)
        frame._refresh_results()
        frame.announcer.say(f"Moved to trash: {b.title}")


def restore(frame: Any, event: Any) -> None:
    """Edit > Restore (Shift+Delete): a text field's cut, else restore the bookmark."""
    if text_takes(frame, event, "Shift+Delete"):
        return
    b = frame._selected_beacon()
    if b:
        frame.store.restore(b.beacon_id)
        frame._refresh_results()
        frame.announcer.say(f"Restored: {b.title}")


def undo(frame: Any, event: Any) -> None:
    """Edit > Undo (Ctrl+Z): a text field's own undo, else the last library change."""
    if text_takes(frame, event, "Ctrl+Z"):
        return
    frame.undo.undo()
    frame._refresh_results()


# -- Enter: Edit > Open ------------------------------------------------------------------


def _in_search_box(frame: Any, control: Any) -> bool:
    """True for the search box or the text field inside it (wxMSW's is composite)."""
    box = frame.search_box
    if control is None:
        return False
    return control is box or control.GetParent() is box


def enter_elsewhere(frame: Any, control: Any) -> None:
    """Enter pressed where no bookmark is what Enter means: do what it means there."""
    if _in_search_box(frame, control):
        if frame.results.GetItemCount():
            list_keys.focus_first_result(frame)  # the reader says the row it lands on
        else:
            frame._refresh_results(say_count=True)  # "0 results" is the news
        return
    if control is not None and control is getattr(frame, "_ai_text", None):
        frame.cmd_ai_choose()  # the AI line's own promise
        return
    if isinstance(control, wx.Button) and control.IsEnabled():
        click = wx.CommandEvent(wx.wxEVT_BUTTON, control.GetId())
        click.SetEventObject(control)
        control.GetEventHandler().ProcessEvent(click)


def open_selected(frame: Any, event: Any) -> None:
    """Edit > Open (Enter): the selected bookmark -- or, for the key, whatever Enter
    means where focus is. A menu choice or the palette always opens the bookmark."""
    focus = list_keys.focused()
    if by_key(frame, event) and focus is not frame.results and focus is not frame.dest_list:
        enter_elsewhere(frame, focus)
        return
    if focus is frame.dest_list:  # Enter, or Edit > Open, on the sidebar
        list_keys.open_destination(frame)
        return
    sel = frame.results.GetFirstSelected()
    if 0 <= sel < len(frame._results_cache):
        frame._open_beacon(frame._results_cache[sel])
