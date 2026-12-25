"""What Shapes the AI: the read-only window over the inventory (#2538).

Shared by QUILL and QUILL Lite, and opened two ways: **What Shapes the AI**
in the AI menu, and the **Loaded** button of every task window.

**Two lists that are never mixed.** *Set up on this computer* is everything
that exists and could change what the AI does. *Loaded by the current task* is
what the task's latest turn was actually sent. A file in the first list that
is missing from the second was not sent, and that is the answer to "why did
it not follow my notes?".

**The controls, in tab order.** The two lists (one sentence a row), Details
(the selected row's own text, read with the arrow keys), Edit in Your Editor,
Show in Folder, Refresh and Close. Both buttons act on the row that was last
selected, and are dimmed when that row has no file behind it.

**Read-only.** Nothing here writes, sends or changes a setting. Edit in Your
Editor opens the local file as a document, so the change is made there, in
the open, and Refresh reads it again.

**Spoken (GATE-13).** Moving through a list is the reader's to say. This
window says only what the reader cannot know: that a file was shown in File
Explorer or could not be, and how many rows a refresh found. Every one goes
through the editor's announcement service, so it is brailled too
(GATE-BRAILLE).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import wx

from quill.core.ai import shaping_inventory as inventory
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_listbox_activation
from quill.ui.dpi import dip_size
from quill.ui.hosted_ai_dialogs import _PAD, _close_row, _read_only, focus_on

__all__ = ["TITLE", "ShapingFrame", "ShapingHooks"]

TITLE = "What Shapes the AI"

NO_FILE = "This row is a setting, not a file, so there is nothing to open."
NOT_EDITABLE = (
    "QUILL keeps this file itself, so it is not opened for editing. Show in Folder finds it."
)


@dataclass
class ShapingHooks:
    """What the window needs from the editor, and nothing more."""

    announce: Callable[[str], None]
    #: ``() -> list[ShapingRow]``: everything set up on this computer.
    available: Callable[[], list[Any]]
    #: ``() -> list[ShapingRow]``: what the current task's latest turn was sent.
    loaded: Callable[[], list[Any]]
    #: ``(path) -> None``: open a local file as a document in this editor.
    open_file: Callable[[Path], None]
    #: ``(path) -> None``: show a file in File Explorer. Raises ``OSError``.
    reveal: Callable[[Path], None] | None = None


class ShapingFrame(wx.Frame):
    """The two lists, Details, Edit in Your Editor, Show in Folder and Refresh."""

    def __init__(self, parent: Any, hooks: ShapingHooks, *, start: str = "") -> None:
        super().__init__(parent, title="What Shapes the AI")  # TITLE
        self._hooks = hooks
        self._rows: dict[str, list[Any]] = {inventory.AVAILABLE: [], inventory.LOADED: []}
        self._active = inventory.LOADED if start == inventory.LOADED else inventory.AVAILABLE
        self.SetHelpText(
            "Lists every file and setting that changes what the AI does, and, apart "
            "from that, what the current task was actually sent. Nothing here changes "
            "anything."
        )

        panel = wx.Panel(self)
        sizer = wx.BoxSizer(wx.VERTICAL)
        panel.SetSizer(sizer)

        available_label = wx.StaticText(panel, label="&Set up on this computer")
        self.available = wx.ListBox(panel, style=wx.LB_SINGLE)
        set_accessible_name(self.available, "Set up on this computer")
        self.available.SetHelpText(
            "Everything on this computer that can change what the AI does: the AI in "
            "use, your custom and writing instructions, saved prompts, skills and "
            "agents, and the open project's instruction files and permissions. A row "
            "here exists; it does not mean a task read it."
        )
        sizer.Add(available_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        sizer.Add(self.available, 2, wx.EXPAND | wx.ALL, _PAD)

        loaded_label = wx.StaticText(panel, label="&Loaded by the current task")
        self.loaded = wx.ListBox(panel, style=wx.LB_SINGLE)
        set_accessible_name(self.loaded, "Loaded by the current task")
        self.loaded.SetHelpText(
            "What the latest turn of the open task was actually sent: its instruction "
            "files, what it was told about earlier turns, and how full its context is "
            "when the engine reports that. A file that is not in this list was not sent."
        )
        sizer.Add(loaded_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        sizer.Add(self.loaded, 2, wx.EXPAND | wx.ALL, _PAD)

        self.details = _read_only(
            panel,
            sizer,
            "&Details",
            "",
            "More about the selected row of the list you were last in: the start of "
            "an instruction file's text, or what a setting does. Read it with the "
            "arrow keys.",
            lines=4,
        )

        self.edit_button = wx.Button(panel, label="&Edit in Your Editor")
        self.edit_button.SetHelpText(
            "Opens the selected row's file as a document, so you can read all of it or "
            "change it. This window changes nothing itself; press Refresh afterwards."
        )
        self.edit_button.Bind(wx.EVT_BUTTON, lambda _e: self.edit())
        self.folder_button = wx.Button(panel, label="Show in &Folder")
        self.folder_button.SetHelpText(
            "Shows the selected row's file in File Explorer, with the file selected."
        )
        self.folder_button.Bind(wx.EVT_BUTTON, lambda _e: self.show_in_folder())
        refresh = wx.Button(panel, label="&Refresh")
        refresh.SetHelpText(
            "Reads everything again, for after you have edited a file or sent another "
            "instruction to the task."
        )
        refresh.Bind(wx.EVT_BUTTON, lambda _e: self.refresh(tell=True))
        _close_row(self, sizer, self.edit_button, self.folder_button, refresh)

        for scope in (inventory.AVAILABLE, inventory.LOADED):
            control = self._list(scope)
            control.Bind(wx.EVT_LISTBOX, lambda _e, s=scope: self._chosen(s))
            # The list with focus is the one Details and the buttons follow: Tab
            # into a list selects nothing new, so no selection event says so.
            # Silent: the reader says the list and its row (GATE-13).
            control.Bind(wx.EVT_SET_FOCUS, lambda e, s=scope: (self._chosen(s), e.Skip()))
            # Enter on a row opens its file, or says why there is none to open.
            apply_listbox_activation(control, lambda _e: self.edit())
        #: The task window whose Loaded button opened this; closing returns there.
        self.return_to: Any = None
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self.SetInitialSize(dip_size(self, 720, 620))
        self.Centre()
        self.refresh()
        focus_on(self, self._list(self._active))

    def _on_close(self, event: Any) -> None:
        """Closing goes back to the task window that opened this, not to the editor."""
        event.Skip()
        target, self.return_to = self.return_to, None
        if target:
            wx.CallAfter(_raise, target)

    # -- the rows ----------------------------------------------------------------- #

    def _list(self, scope: str) -> wx.ListBox:
        return self.loaded if scope == inventory.LOADED else self.available

    def show_scope(self, scope: str) -> None:
        """Put focus on *scope*'s list the next time this window takes focus."""
        if scope in self._rows:
            self._active = scope
            focus_on(self, self._list(scope))
            self._show_details()

    def refresh(self, *, tell: bool = False) -> None:
        """Read both scopes again, keeping each list's selection where it was."""
        for scope, read in (
            (inventory.AVAILABLE, self._hooks.available),
            (inventory.LOADED, self._hooks.loaded),
        ):
            control = self._list(scope)
            index = control.GetSelection()
            before = self._rows[scope]
            was = _row_key(before[index]) if 0 <= index < len(before) else None
            try:
                rows = list(read())
            except Exception as error:  # noqa: BLE001 - a list that cannot be read says so
                rows = [
                    inventory.ShapingRow(scope, "error", f"This list could not be read: {error}.")
                ]
            self._rows[scope] = rows
            control.Set([row.sentence for row in rows])
            if rows:
                # The same row, wherever it now is; the same place only when it is gone.
                keys = [_row_key(row) for row in rows]
                keep = keys.index(was) if was in keys else min(max(index, 0), len(rows) - 1)
                control.SetSelection(keep)
        self._show_details()
        if tell:
            # A refresh changes rows under focus without a selection change, which
            # the reader does not say: the counts are the news.
            counts = ", ".join(self._counted(scope) for scope in self._rows)
            self._hooks.announce(f"Refreshed. {counts}.")

    def _counted(self, scope: str) -> str:
        rows = self._rows[scope]
        name = (
            "set up on this computer"
            if scope == inventory.AVAILABLE
            else "loaded by the current task"
        )
        if len(rows) == 1 and rows[0].kind == "error":
            return f"the list of what is {name} could not be read"
        return f"{len(rows)} {name}"

    def _chosen(self, scope: str) -> None:
        self._active = scope
        self._show_details()

    def selected(self) -> Any:
        """The row the buttons act on: the selected row of the list you were last in."""
        rows = self._rows[self._active]
        index = self._list(self._active).GetSelection()
        return rows[index] if 0 <= index < len(rows) else None

    def _show_details(self) -> None:
        row = self.selected()
        detail = ""
        if row is not None:
            parts = [row.detail] if row.detail else []
            if row.path is not None:
                parts.append(f"File: {row.path}")
            if row.path is None:
                parts.append(NO_FILE)  # why Edit and Show in Folder are unavailable
            elif not row.editable:
                parts.append(NOT_EDITABLE)
            detail = "\n\n".join(parts)
        self.details.SetValue(detail)
        has_file = bool(row is not None and row.path is not None)
        self.edit_button.Enable(bool(has_file and row.editable))
        self.folder_button.Enable(has_file)

    # -- the two actions ---------------------------------------------------------- #

    def edit(self) -> None:
        """Open the selected row's file as a document. Never writes it."""
        row = self.selected()
        if row is None or row.path is None:
            self._hooks.announce(NO_FILE)
            return
        if not row.editable:
            self._hooks.announce(NOT_EDITABLE)
            return
        path = Path(row.path)
        if not path.is_file():
            self._hooks.announce(f"{path.name} is no longer there. Press Refresh.")
            return
        # The document taking focus is what the reader announces; only failure is ours.
        try:
            self._hooks.open_file(path)
        except Exception as error:  # noqa: BLE001 - a file that will not open says why
            self._hooks.announce(f"{path.name} could not be opened: {error}.")

    def show_in_folder(self) -> None:
        """Show the selected row's file in File Explorer, selected."""
        row = self.selected()
        if row is None or row.path is None:
            self._hooks.announce(NO_FILE)
            return
        path = Path(row.path)
        if not path.exists():
            self._hooks.announce(f"{path.name} is no longer there. Press Refresh.")
            return
        reveal = self._hooks.reveal
        if reveal is None:
            from quill.core.file_manager import reveal_in_file_manager

            reveal = reveal_in_file_manager
        try:
            reveal(path)
        except OSError as error:
            self._hooks.announce(f"File Explorer could not be opened: {error}.")
            return
        self._hooks.announce(f"Showing {path.name} in File Explorer.")


def _row_key(row: Any) -> tuple[Any, ...]:
    """What makes a row the same row after a refresh."""
    return (row.kind, row.path, row.sentence)


def _raise(window: Any) -> None:
    if window:  # it may have closed in the meantime
        window.Raise()
