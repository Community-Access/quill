"""One Go To dialog, with a target kind -- Word's shape, and the family's.

``Ctrl+G`` has meant "go to line" in Notepad since Windows 3.1 and "go to
anything -- a line, a page, a bookmark, a heading" in Word for almost as long.
QUILL Lite had the Notepad half and reached bookmarks and headings through two
other commands on two other chords; QUILL had Go To Line and Go To Page as
separate commands and its bookmarks under a third. Three surfaces for one verb
is three places to look and three things to learn (bad.md 5.4, P1.6, P2.3).

Shared, so both editors open the same window. The host supplies the targets it
has, and the radio box shows only the kinds it was given rather than a greyed
row for a thing this document does not have. QUILL Lite offers **Page** only
when the document has real pages (a PDF's form feeds, 2026-10-15); both editors
offer **Outline** when a PDF brought one, from the shared
:func:`quill.core.pdf_open.outline_places`.

**A radio box rather than a drop-down**, and the reason is a listener's: a
``wx.Choice`` announces the kind you land on and nothing else, so finding out
what the alternatives are means opening it, and *changing* it means opening it
again. Arrow keys walk a radio box and every stop says its own name. The number
field and the list are both present the whole time and the irrelevant one is
disabled, which announces itself as unavailable -- a control that vanished would
leave somebody hunting a window that has changed shape underneath them (the same
rule the two tag pickers follow).
"""

from __future__ import annotations

from dataclasses import dataclass

import wx

from quill.ui.accessible_group import GroupedRadioBox
from quill.ui.dialog_contract import (
    apply_listbox_activation,
    apply_modal_ids,
    set_accessible_name,
    show_message_box,
    show_modal_dialog,
)
from quill.ui.dpi import dip_size

__all__ = ["GoToResult", "GoToTarget", "ask_go_to"]

#: Uniform padding, matching the dialogs this one sits beside.
_PAD = 8


@dataclass(frozen=True, slots=True)
class GoToTarget:
    """One place the dialog can offer: a label to read, and where it is."""

    #: What the row says. Led by the thing that identifies it -- "3, Installing"
    #: rather than "Installing (bookmark 3)" -- so a listener can pick it out of
    #: a list by its first word (bad.md 5.2).
    label: str
    #: The character offset to land on.
    position: int


@dataclass(frozen=True, slots=True)
class GoToResult:
    """What the user asked for: a line number, or a position."""

    #: 1-based, when the Line kind was chosen. ``None`` otherwise.
    line: int | None = None
    #: A character offset, when a bookmark or a heading was chosen.
    position: int | None = None


def ask_go_to(
    parent: wx.Window,
    *,
    line: int,
    last_line: int,
    kinds: dict[str, list[GoToTarget]],
    initial_kind: str | None = None,
) -> GoToResult | None:
    """Ask where to go. Returns the answer, or ``None`` on Escape.

    *kinds* maps a kind's name -- "Bookmark", "Heading", "Page", "Outline" --
    to the targets under it. A kind with no targets is still offered and says
    so when chosen: "no headings in this document" is a fact worth hearing, and
    a radio box whose rows come and go with the document is one whose shape
    nobody can learn. Line is always first and always present.
    *initial_kind* opens on that kind instead of Line (Enter on a Page cell).
    """
    dialog = wx.Dialog(parent, title="Go To", style=wx.DEFAULT_DIALOG_STYLE)
    root = wx.BoxSizer(wx.VERTICAL)

    names = ["Line", *kinds]
    kind_box = GroupedRadioBox(dialog, label="Go to", choices=names, majorDimension=1)
    kind_box.SetHelpText(
        "What to go to. Line asks for a number; the others offer a list of the "
        "places in this document. Arrow between kinds, then press Tab for details."
    )
    root.Add(kind_box, 0, wx.EXPAND | wx.ALL, _PAD)

    line_label = wx.StaticText(dialog, label=f"Line &number (1 to {last_line}):")
    line_field = wx.TextCtrl(dialog, value=str(line), style=wx.TE_PROCESS_ENTER)
    set_accessible_name(line_field, f"Line number, 1 to {last_line}")
    line_field.SetHelpText(
        "Type a line number and press Enter. Past the end of the document takes "
        "you to the last line rather than refusing."
    )
    root.Add(line_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
    root.Add(line_field, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, _PAD)

    list_label = wx.StaticText(dialog, label="&Places:")
    places = wx.ListBox(dialog, choices=[], style=wx.LB_SINGLE)
    set_accessible_name(places, "Places")
    places.SetHelpText(
        "The pages, bookmarks, headings or PDF outline entries in this document, "
        "in the order they appear. Choose one and press Enter to go there."
    )
    root.Add(list_label, 0, wx.LEFT | wx.RIGHT, _PAD)
    root.Add(places, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, _PAD)

    root.Add(dialog.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.EXPAND | wx.ALL, _PAD)
    dialog.SetSizerAndFit(root)
    dialog.SetSize(dip_size(dialog, 480, 420))

    def _chosen_kind() -> str:
        return names[max(0, kind_box.GetSelection())]

    def _sync() -> None:
        """Show the control the chosen kind needs, and disable the other.

        Disabled rather than hidden: a control a reader can still reach and that
        announces itself as unavailable is a window whose shape stays the same,
        and one that vanished would leave somebody Tabbing through a layout that
        had moved under them.
        """
        kind = _chosen_kind()
        on_line = kind == "Line"
        line_field.Enable(on_line)
        places.Enable(not on_line)
        if on_line:
            places.Set([])
            return
        targets = kinds.get(kind, [])
        places.Set([target.label for target in targets])
        if targets:
            places.SetSelection(0)

    def _on_kind(_event: wx.CommandEvent) -> None:
        _sync()

    def _destination() -> GoToResult | None:
        kind = _chosen_kind()
        if kind == "Line":
            try:
                wanted = int(line_field.GetValue().strip())
            except ValueError:
                show_message_box(
                    "Enter a line number and try again.",
                    "Go To",
                    wx.OK | wx.ICON_INFORMATION,
                    dialog,
                )
                line_field.SetFocus()
                line_field.SelectAll()
                return None
            return GoToResult(line=max(1, min(last_line, wanted)))
        index = places.GetSelection()
        targets = kinds.get(kind, [])
        if index == wx.NOT_FOUND or not 0 <= index < len(targets):
            show_message_box(
                f"No {kind.lower()} is selected. Choose a destination or change the kind.",
                "Go To",
                wx.OK | wx.ICON_INFORMATION,
                dialog,
            )
            (places if targets else kind_box).SetFocus()
            return None
        return GoToResult(position=targets[index].position)

    def _accept(_event: object) -> None:
        if _destination() is not None:
            dialog.EndModal(wx.ID_OK)

    dialog.Bind(wx.EVT_BUTTON, _accept, id=wx.ID_OK)
    kind_box.Bind(wx.EVT_RADIOBOX, _on_kind)
    line_field.Bind(wx.EVT_TEXT_ENTER, _accept)
    # Enter and Space as well as a double-click. A wx.ListBox raises no
    # item-activated event of its own, so binding only the double-click leaves
    # the whole list unreachable from the keyboard -- which in this window is
    # every bookmark and every heading (GATE-13).
    apply_listbox_activation(places, _accept)

    apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
    if initial_kind in names:
        kind_box.SetSelection(names.index(initial_kind))
    kind_box.SetFocus()
    # Only opening the dialog moves focus. Keep subsequent arrows in the group.
    _sync()
    if _chosen_kind() == "Line":
        line_field.SetFocus()
        line_field.SelectAll()
    elif kinds.get(_chosen_kind()):
        places.SetFocus()
    try:
        if show_modal_dialog(dialog, "Go To") != wx.ID_OK:
            return None
        return _destination()
    finally:
        dialog.Destroy()
