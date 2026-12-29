"""A subscribed library's entries, read-only, and the community list (IW-LIB-5, -6, -10).

**Library Entries** lists what a library holds. Nothing in it can be edited --
a subscribed entry is the publisher's -- so the window offers exactly two
things: **Copy to My Abbreviations**, an editable copy that is yours and so
wins from then on, and, for a library on a folder you can write to, **Edit
Shared Entry**, which changes the team library itself through the merge
check that never overwrites anybody's change (:mod:`quill.core.expansion.libraries.team`).

**Community Libraries** asks before fetching the reviewed list from the QUILL
site, then lets one be picked; the caller subscribes to it as a signed web
address.

Hardened dialog (A11Y-4): exposes ``close()``.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

import wx

from quill.core.expansion.libraries.store import Subscription
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size

__all__ = ["ENTRIES_TITLE", "LibraryEntriesDialog", "choose_community_library", "entry_row"]

ENTRIES_TITLE = "Library Entries"


def entry_row(entry: Any, held: bool) -> str:
    """ "sig: The help desk", with "off until keys are allowed" when held back."""
    text = " ".join(str(entry.expansion).split())
    if len(text) > 70:
        text = text[:67] + "..."
    note = ", off until keys are allowed" if held else ""
    return f"{entry.abbreviation}: {text}{note}"


class LibraryEntriesDialog:
    """One library's entries; copy one to your own, or edit the shared one."""

    def __init__(self, parent: object, host: Any, sub: Subscription) -> None:
        self._host = host
        self._sub = sub
        self.title = ENTRIES_TITLE
        self.dialog = wx.Dialog(
            parent, title=ENTRIES_TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 480, 380))
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self.dialog, label=f"&Entries in {sub.title}:"), 0, wx.ALL, 8)
        self.list = wx.ListBox(self.dialog, choices=[])
        self.list.SetName("Entries")
        self.list.SetHelpText(
            "Every entry in this library: its trigger, then what it types. They are "
            "read-only. An entry that presses keys says it is off until keys are "
            "allowed for the library."
        )
        root.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.copy = wx.Button(self.dialog, label="&Copy to My Abbreviations")
        self.copy.SetHelpText(
            "Make an editable copy of the selected entry in your own abbreviations. "
            "Your copy comes first, so it is the one that expands from now on; the "
            "library's own entry is left as it is."
        )
        self.edit = wx.Button(self.dialog, label="Edit &Shared Entry...")
        self.edit.SetHelpText(
            "Change what the selected entry types in the shared library itself, for "
            "everybody subscribed. If somebody changed it since this list was read, "
            "nothing is overwritten: you are told what it says now."
        )
        row.Add(self.copy, 0, wx.RIGHT, 6)
        row.Add(self.edit, 0)
        root.Add(row, 0, wx.ALL, 8)
        close = wx.Button(self.dialog, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Close this list.")
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        bottom.AddStretchSpacer(1)
        bottom.Add(close, 0)
        root.Add(bottom, 0, wx.EXPAND | wx.ALL, 8)
        self.dialog.SetSizer(root)
        self.dialog.Layout()
        apply_modal_ids(self.dialog, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        self.copy.Bind(wx.EVT_BUTTON, lambda _e: self.copy_selected())
        self.edit.Bind(wx.EVT_BUTTON, lambda _e: self.edit_selected())
        self.refresh(0)
        self.list.SetFocus()

    def show(self) -> int:
        """Show the window through the host's accessible modal helper."""
        return int(self._host.show_modal(self.dialog, self.title))

    def close(self) -> None:
        self.dialog.Destroy()

    def _entries(self) -> list[Any]:
        content = self._host.libraries().content(self._sub.id)
        return list(content.entries) if content is not None else []

    def refresh(self, select: int | None = None) -> None:
        from quill.core.expansion.libraries.layering import held_back

        index = self.list.GetSelection() if select is None else select
        entries = self._entries()
        self.list.Set(
            [entry_row(e, held_back(e, self._sub)) for e in entries] or ["This library is empty."]
        )
        if entries:
            self.list.SetSelection(min(max(index, 0), len(entries) - 1))
        self.copy.Enable(bool(entries))
        self.edit.Enable(bool(entries) and self.shared_folder() is not None)

    def shared_folder(self) -> Path | None:
        """The team library's folder, when this subscription is one Inkwell can write."""
        import os

        if self._sub.kind != "folder":
            return None
        folder = Path(self._sub.source)
        return folder if folder.is_dir() and os.access(folder, os.W_OK) else None

    def selected(self) -> Any | None:
        entries = self._entries()
        index = self.list.GetSelection()
        return entries[index] if 0 <= index < len(entries) else None

    def copy_selected(self) -> None:
        from quill.core.expansion.libraries.layering import copy_to_mine, layer_entries

        entry = self.selected()
        content = self._host.libraries().content(self._sub.id)
        if entry is None or content is None:
            return
        layered = next(
            e for e in layer_entries(self._sub, content) if e.abbreviation == entry.abbreviation
        )
        library = self._host.user_library()
        copy = copy_to_mine(layered, library)
        if not self._host.save_user_library():
            if copy in library.abbreviations:
                library.abbreviations.remove(copy)
            self._host.announce("Your abbreviations could not be saved, so nothing was copied.")
            return
        self._host.libraries_changed()
        self._host.announce(
            f"Copied {copy.abbreviation} to your abbreviations, in the {copy.category} group. "
            "Yours is the one that expands now."
        )

    def edit_selected(self) -> None:
        from quill.core.expansion.libraries.team import EditConflictError, save_shared_entry
        from quill.ui.cancel_prompts import ask_text

        entry, folder = self.selected(), self.shared_folder()
        if entry is None or folder is None:
            return
        text = ask_text(
            self.dialog,
            "Edit Shared Entry",
            f"What {entry.abbreviation} types, for everybody subscribed:",
            value=entry.expansion,
            multiline=True,
            show_modal=self._host.show_modal,
        )
        if text is None or text == entry.expansion:
            return
        try:
            said = save_shared_entry(folder, entry, replace(entry, expansion=text))
        except EditConflictError as error:
            self._host.announce(str(error.args[0]))
            return
        except OSError:
            self._host.announce("The shared library could not be saved. Nothing was changed.")
            return
        self._host.announce(said)
        service = self._host.libraries()
        service.check(self._sub.id, self._host.user_library())
        self._host.libraries_changed()
        self.refresh()


def choose_community_library(parent: Any, host: Any, on_pick: Any) -> None:
    """Ask, fetch the reviewed list in the background, then offer it; *on_pick* gets one."""
    from quill.core.expansion.libraries.community import COMMUNITY_INDEX, fetch_community
    from quill.ui.cancel_prompts import ask_yes_no_cancel

    agreed = ask_yes_no_cancel(
        parent,
        "Community Libraries",
        "Quill Inkwell will fetch the list of reviewed community libraries from "
        f"{COMMUNITY_INDEX}. Nothing about you is sent. Fetch it?",
        show_modal=host.show_modal,
    )
    if not agreed:
        return
    getter = host.libraries().getter

    def work() -> Any:
        try:
            return fetch_community(getter)
        except Exception as error:  # noqa: BLE001 - the reason is said
            return error

    def done(found: Any) -> None:
        if isinstance(found, BaseException):
            host.announce(
                str(found.args[0]) if found.args else "The community list could not be fetched."
            )
            return
        if not found:
            host.announce("The community list has no libraries yet.")
            return
        rows = [c.row for c in found]
        chooser = wx.SingleChoiceDialog(
            parent, "Library to subscribe to:", "Community Libraries", rows
        )
        try:
            if host.show_modal(chooser, "Community Libraries") != wx.ID_OK:
                return
            picked = found[chooser.GetSelection()]
        finally:
            chooser.Destroy()
        on_pick(picked)

    host.background("inkwell-community-list", work, done)
