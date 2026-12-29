"""Groups: switch a whole group on or off, give it its programs, hear conflicts.

IW-ORG-1, IW-ORG-2 and IW-ORG-4, shared by Quill Inkwell, QUILL and QUILL
Lite through Manage Abbreviations' Groups button. A group is the category
field every entry already has ("Work", "Spanish", "Medical terms"):

* **Turn Off / Turn On** (Space, or Alt+O) switches every entry in the group
  as a set without deleting any (:meth:`AbbreviationLibrary.set_group_on`);
  each entry keeps its own on/off switch, so turning the group back on puts
  back exactly what was there.
* **Programs** (Alt+P) sets the programs every entry in the group expands in,
  or never expands in (:mod:`quill.ui.abbreviation_programs_dialog`).
* **How It Arrives** (Alt+A) gives the group its own typing or pasting choice
  (IW-ORG-3): an entry's own choice comes first, then the group's, then the
  program's (:func:`quill.core.expansion.targets.delivery_for`).
* **Conflicts** lists every trigger two entries share and every trigger that
  is the start of another, in words (:mod:`quill.core.expansion.conflicts`).

The family list pattern: a plain list whose rows say their state in words
("Work, on, 12 abbreviations, every program") -- no check boxes inside it --
and a context menu (the Applications key or Shift+F10) with both commands.
Every change saves at once, as the rest of Manage Abbreviations does.

Hardened dialog (A11Y-4): exposes ``show()`` and ``close()``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size

__all__ = ["GroupsDialog", "group_names", "group_row"]

_AUTOCORRECT = "AutoCorrect"


def group_names(library: Any) -> list[str]:
    """Every named group, sorted; AutoCorrect corrections are not a group here."""
    return sorted(
        {a.category for a in library.abbreviations if a.category and a.category != _AUTOCORRECT},
        key=str.casefold,
    )


def _members(library: Any, group: str) -> list[Any]:
    return [a for a in library.abbreviations if a.category == group]


def _programs_of(members: list[Any]) -> tuple[tuple[str, ...], tuple[str, ...]] | None:
    """``(only in, never in)`` every member shares, or None when they differ."""
    found = {
        (tuple(getattr(a, "apps", ()) or ()), tuple(getattr(a, "deny_apps", ()) or ()))
        for a in members
    }
    return next(iter(found)) if len(found) == 1 else None


#: A group's delivery -> how its row and the menu say it (IW-ORG-3).
DELIVERY_WORDS: dict[str, str] = {"type": "always typed", "paste": "always offered to paste"}
_DELIVERY_ROWS: tuple[tuple[str, str], ...] = (
    ("inherit", "&Follow each program"),
    ("type", "Always &type"),
    ("paste", "Always offer a copy to &paste"),
)


def group_row(library: Any, group: str) -> str:
    """ "Work, on, 12 abbreviations, every program" -- the row as it is read."""
    from quill.ui.abbreviation_programs_dialog import describe_programs

    members = _members(library, group)
    state = "on" if library.group_is_on(group) else "off"
    noun = "abbreviation" if len(members) == 1 else "abbreviations"
    programs = _programs_of(members)
    where = "different programs" if programs is None else describe_programs(*programs).lower()
    row = f"{group}, {state}, {len(members)} {noun}, {where}"
    delivery = DELIVERY_WORDS.get(library.delivery_of(group), "")
    return f"{row}, {delivery}" if delivery else row


class GroupsDialog:
    """Every group, its switch and its programs, and the library's conflicts."""

    def __init__(
        self,
        parent: object,
        library: Any,
        save: Callable[[], bool],
        announce: Callable[[str], None] | None = None,
    ) -> None:
        self._library = library
        self._save = save
        self._announce = announce or (lambda _message: None)
        self.names: list[str] = group_names(library)
        self.dialog = wx.Dialog(
            parent, title="Abbreviation Groups", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 480, 420))
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self.dialog, label="&Groups:"), 0, wx.ALL, 8)
        self.list = wx.ListBox(self.dialog, choices=[])
        self.list.SetName("Groups")
        self.list.SetHelpText(
            "Each group with whether it is on, how many abbreviations it has and the "
            "programs they work in. A group is the Category you give an abbreviation. "
            "Space turns the selected group off or on; the Applications key or "
            "Shift+F10 opens a menu with Turn Off and Programs."
        )
        root.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.toggle = wx.Button(self.dialog, label="Turn &Off")
        self.toggle.SetHelpText(
            "Turn the selected group off, so none of its abbreviations expands or "
            "appears in Quick Insert, or back on. Nothing is deleted, and each "
            "abbreviation keeps its own Enabled setting."
        )
        self.programs = wx.Button(self.dialog, label="&Programs...")
        self.programs.SetHelpText(
            "Choose the programs every abbreviation in the selected group expands in. "
            "What you choose replaces each one's own list."
        )
        self.delivery = wx.Button(self.dialog, label="How It &Arrives...")
        self.delivery.SetHelpText(
            "Choose how Quill Inkwell puts the selected group's abbreviations into "
            "other programs: follow each program's choice, always type them, or "
            "always offer a copy to paste. An abbreviation's own choice still comes "
            "first."
        )
        row.Add(self.toggle, 0, wx.RIGHT, 6)
        row.Add(self.programs, 0, wx.RIGHT, 6)
        row.Add(self.delivery, 0)
        root.Add(row, 0, wx.ALL, 8)
        root.Add(wx.StaticText(self.dialog, label="&Conflicts:"), 0, wx.LEFT | wx.RIGHT, 8)
        self.conflicts = wx.TextCtrl(
            self.dialog, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self.dialog, -1, 110)
        )
        self.conflicts.SetName("Conflicts")
        self.conflicts.SetHelpText(
            "Every trigger two abbreviations share, and every trigger that is the start "
            "of another, one per line, with the group each is in. Edit either one in "
            "Manage Abbreviations to fix it."
        )
        root.Add(self.conflicts, 0, wx.EXPAND | wx.ALL, 8)
        close = wx.Button(self.dialog, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Close this window. Every change is already saved.")
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        bottom.AddStretchSpacer(1)
        bottom.Add(close, 0)
        root.Add(bottom, 0, wx.EXPAND | wx.ALL, 8)
        self.dialog.SetSizer(root)
        self.dialog.Layout()
        apply_modal_ids(self.dialog, cancel_id=wx.ID_CANCEL, cancel_label="Close")

        self.toggle.Bind(wx.EVT_BUTTON, lambda _e: self.toggle_selected())
        self.programs.Bind(wx.EVT_BUTTON, lambda _e: self.choose_programs())
        self.delivery.Bind(wx.EVT_BUTTON, lambda _e: self.choose_delivery())
        self.list.Bind(wx.EVT_LISTBOX, lambda _e: self.sync())
        self.list.Bind(wx.EVT_KEY_DOWN, self._on_list_key)
        from quill.ui.list_context_menu import bind_list_context_menu

        bind_list_context_menu(self.list, self.context_rows)
        self.refresh(select=0)
        self.list.SetFocus()

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()

    # -- state -------------------------------------------------------------------

    def selected(self) -> str:
        index = self.list.GetSelection()
        return self.names[index] if 0 <= index < len(self.names) else ""

    def refresh(self, select: int | None = None) -> None:
        from quill.core.expansion.conflicts import library_conflicts

        index = self.list.GetSelection() if select is None else select
        self.names = group_names(self._library)
        self.list.Set([group_row(self._library, name) for name in self.names])
        if self.names:
            self.list.SetSelection(min(max(index, 0), len(self.names) - 1))
        lines = library_conflicts(self._library.abbreviations)
        self.conflicts.SetValue(
            "\n".join(lines) if lines else "No conflicts: every trigger is its own."
        )
        self.sync()

    def sync(self) -> None:
        group = self.selected()
        on = bool(group) and self._library.group_is_on(group)
        self.toggle.SetLabel("Turn &Off" if on or not group else "Turn &On")
        self.toggle.Enable(bool(group))
        self.programs.Enable(bool(group))
        self.delivery.Enable(bool(group))

    def context_rows(self) -> list[Any]:
        from quill.ui.list_context_menu import ContextRow

        group = self.selected()
        on = bool(group) and self._library.group_is_on(group)
        return [
            ContextRow(
                "Turn &Off" if on or not group else "Turn &On",
                "Space",
                self.toggle_selected,
                bool(group),
            ),
            ContextRow("&Programs...", "Alt+P", self.choose_programs, bool(group)),
            ContextRow("How It &Arrives...", "Alt+A", self.choose_delivery, bool(group)),
        ]

    # -- commands ----------------------------------------------------------------

    def toggle_selected(self) -> None:
        group = self.selected()
        if not group:
            self._announce("No group selected. Give an abbreviation a category to make one.")
            return
        on = not self._library.group_is_on(group)
        self._library.set_group_on(group, on)
        if not self._save():
            self._library.set_group_on(group, not on)
            self.refresh()
            return
        count = len(_members(self._library, group))
        noun = "abbreviation" if count == 1 else "abbreviations"
        if on:
            self._announce(f"{group} is on: its {count} {noun} expand again.")
        else:
            self._announce(f"{group} is off: its {count} {noun} will not expand.")
        self.refresh()

    def choose_programs(self) -> None:
        from quill.ui.abbreviation_programs_dialog import choose_program_rule

        group = self.selected()
        if not group:
            self._announce("No group selected.")
            return
        members = _members(self._library, group)
        apps, deny = _programs_of(members) or ((), ())
        chosen = choose_program_rule(
            self.dialog,
            apps,
            deny,
            what=f"every abbreviation in {group}",
            announce=self._announce,
        )
        if chosen is None:
            return
        before = [(a, a.apps, a.deny_apps) for a in members]
        for entry in members:
            entry.apps, entry.deny_apps = chosen
        if not self._save():
            for entry, old_apps, old_deny in before:
                entry.apps, entry.deny_apps = old_apps, old_deny
        self.refresh()
        self.list.SetFocus()

    def delivery_menu(self) -> tuple[Any, dict[int, str]]:
        """How It Arrives as a menu, the group's own choice checked; ``{id: mode}``."""
        menu = wx.Menu()
        rows: dict[int, str] = {}
        current = self._library.delivery_of(self.selected())
        for offset, (mode, label) in enumerate(_DELIVERY_ROWS):
            item_id = 0x7D00 + offset
            menu.AppendRadioItem(item_id, label)
            menu.Check(item_id, mode == current)
            rows[item_id] = mode
        return menu, rows

    def choose_delivery(self) -> None:
        """How It Arrives: the group's typing or pasting choice (IW-ORG-3)."""
        group = self.selected()
        if not group:
            self._announce("No group selected.")
            return
        menu, rows = self.delivery_menu()
        try:
            chosen = self.dialog.GetPopupMenuSelectionFromUser(menu, self.delivery.GetPosition())
        finally:
            menu.Destroy()
        if chosen in rows:
            self.set_delivery(group, rows[chosen])

    def set_delivery(self, group: str, mode: str) -> None:
        """Give *group* *mode* ("inherit", "type" or "paste"), save, and say so."""
        previous = self._library.delivery_of(group)
        self._library.set_delivery(group, mode)
        if not self._save():
            self._library.set_delivery(group, previous)
            self.refresh()
            return
        if mode == "inherit":
            self._announce(f"{group} follows each program's choice.")
        else:
            self._announce(f"{group} is {DELIVERY_WORDS[mode]}.")
        self.refresh()
        self.list.SetFocus()

    def _on_list_key(self, event: Any) -> None:
        if event.GetKeyCode() == wx.WXK_SPACE and not event.HasAnyModifiers():
            self.toggle_selected()
            return
        event.Skip()
