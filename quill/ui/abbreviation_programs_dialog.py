"""Programs: where an abbreviation, or a whole group, may expand (IW-ORG-2).

The opposite of Excluded Applications: "only in Outlook and Thunderbird". The
list is :attr:`quill.core.abbreviations.Abbreviation.apps`, which the matcher
already honours -- an empty list means every program, and that is what every
entry starts as. The screen is the family list pattern: a box to type a
program's name or pick one that is running now, Add, and a list with Remove
(Delete, or the Applications key for a menu). No check boxes inside the list.

Only Quill Inkwell types into other programs, so this only bites there; in
QUILL's own editor and QUILL Lite an entry expands wherever the editor is.

Hardened dialog (A11Y-4): exposes ``show()`` and ``close()``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

import wx

from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size

__all__ = [
    "ProgramsDialog",
    "choose_programs",
    "describe_programs",
    "program_stem",
    "running_program_stems",
]


def program_stem(text: str) -> str:
    """What a typed or picked name is kept as: ``Outlook.exe`` -> ``outlook``."""
    name = text.strip().strip('"').replace("/", "\\").rsplit("\\", 1)[-1].strip().lower()
    return name[:-4] if name.endswith(".exe") else name


def describe_programs(apps: Iterable[str]) -> str:
    """ "Every program", or the programs by name, for the edit window's summary."""
    names = [a for a in apps if a]
    return ", ".join(names) if names else "Every program"


def running_program_stems(exclude: Iterable[str] = ()) -> list[str]:
    """Programs running now, as stems, sorted, for the Add box.

    A convenience: when the list cannot be read the box is simply empty and a
    name can still be typed.
    """
    skip = {program_stem(name) for name in exclude}
    names: set[str] = set()
    try:
        import psutil

        for process in psutil.process_iter(["name"]):
            raw = str(process.info.get("name") or "").strip().lower()
            if raw.endswith(".exe"):
                stem = program_stem(raw)
                if stem and stem not in skip:
                    names.add(stem)
    except Exception:  # noqa: BLE001 - no psutil, or a process that vanished
        return []
    return sorted(names)


class ProgramsDialog:
    """Choose the programs an entry (or every entry in a group) expands in."""

    def __init__(
        self,
        parent: object,
        apps: Iterable[str] = (),
        *,
        what: str = "this abbreviation",
        announce: Callable[[str], None] | None = None,
    ) -> None:
        self._announce = announce or (lambda _message: None)
        self.names: list[str] = sorted({program_stem(a) for a in apps if program_stem(a)})
        self.dialog = wx.Dialog(parent, title="Programs", style=wx.DEFAULT_DIALOG_STYLE)
        self.dialog.SetMinSize(dip_size(self.dialog, 380, 320))
        self.dialog.SetHelpText(
            f"The programs {what} expands in. Leave the list empty for every program."
        )
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self.dialog, label=f"Programs {what} &works in:"), 0, wx.ALL, 8)
        self.list = wx.ListBox(self.dialog, choices=self.names)
        self.list.SetName(f"Programs {what} works in")
        self.list.SetHelpText(
            f"The programs {what} expands in, by name. An empty list means every "
            "program. Delete removes the selected program; the Applications key or "
            "Shift+F10 opens a menu with Remove. Kept when you press OK."
        )
        root.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        root.Add(wx.StaticText(self.dialog, label="Add a &program:"), 0, wx.ALL, 8)
        self.entry = wx.ComboBox(
            self.dialog, choices=running_program_stems(self.names), style=wx.TE_PROCESS_ENTER
        )
        self.entry.SetName("Add a program")
        self.entry.SetHelpText(
            "Type a program's name, such as outlook, or pick one that is running now "
            "from the list, then press Add."
        )
        root.Add(self.entry, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.add = wx.Button(self.dialog, label="&Add")
        self.add.SetHelpText("Add the program in the box to the list.")
        self.remove = wx.Button(self.dialog, label="&Remove")
        self.remove.SetHelpText("Remove the selected program from the list.")
        row.Add(self.add, 0, wx.RIGHT, 6)
        row.Add(self.remove, 0)
        root.Add(row, 0, wx.ALL, 8)
        buttons = self.dialog.CreateButtonSizer(wx.OK | wx.CANCEL)
        if buttons is not None:
            root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        self.dialog.SetSizer(root)
        self.dialog.Layout()
        apply_modal_ids(self.dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)

        self.add.Bind(wx.EVT_BUTTON, lambda _e: self.add_typed())
        self.remove.Bind(wx.EVT_BUTTON, lambda _e: self.remove_selected())
        self.entry.Bind(wx.EVT_TEXT_ENTER, lambda _e: self.add_typed())
        self.list.Bind(wx.EVT_LISTBOX, lambda _e: self.sync())
        self.list.Bind(wx.EVT_KEY_DOWN, self._on_list_key)
        from quill.ui.list_context_menu import ContextRow, bind_list_context_menu

        bind_list_context_menu(
            self.list,
            lambda: [ContextRow("&Remove", "Delete", self.remove_selected, self.selected() != "")],
        )
        self.sync()
        (self.list if self.names else self.entry).SetFocus()

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()

    @property
    def apps(self) -> tuple[str, ...]:
        return tuple(self.names)

    def selected(self) -> str:
        index = self.list.GetSelection()
        return self.names[index] if 0 <= index < len(self.names) else ""

    def sync(self) -> None:
        """Remove is available only with a program selected."""
        self.remove.Enable(bool(self.selected()))

    def add_typed(self) -> None:
        name = program_stem(str(self.entry.GetValue()))
        if not name:
            self._announce("Type a program's name first, such as outlook.")
            return
        if name in self.names:
            self._announce(f"{name} is already in the list.")
        else:
            self.names = sorted({*self.names, name})
            self.list.Set(self.names)
            self._announce(f"Added {name}.")
        self.list.SetSelection(self.names.index(name))
        self.entry.SetValue("")
        self.sync()

    def remove_selected(self) -> None:
        name = self.selected()
        if not name:
            self._announce("No program selected.")
            return
        index = self.names.index(name)
        self.names = [n for n in self.names if n != name]
        self.list.Set(self.names)
        if self.names:
            self.list.SetSelection(min(index, len(self.names) - 1))
            self.list.SetFocus()
        else:
            self.entry.SetFocus()
        self._announce(f"Removed {name}." + ("" if self.names else " It works in every program."))
        self.sync()

    def _on_list_key(self, event: Any) -> None:
        if event.GetKeyCode() == wx.WXK_DELETE and not event.HasAnyModifiers():
            self.remove_selected()
            return
        event.Skip()


def choose_programs(
    parent: object,
    apps: Iterable[str],
    *,
    what: str = "this abbreviation",
    announce: Callable[[str], None] | None = None,
) -> tuple[str, ...] | None:
    """The programs chosen, or ``None`` when Cancel was pressed."""
    dialog = ProgramsDialog(parent, apps, what=what, announce=announce)
    try:
        return dialog.apps if dialog.show() == wx.ID_OK else None
    finally:
        dialog.close()
