"""One trigger, several entries: a small list to choose from (IW-TPL-17).

When the trigger just typed belongs to more than one entry ("sig" for a work
signature and a home one), Quill Inkwell types nothing yet and opens this list.
Its title is the sentence -- "sig: 3 choices" -- so the screen reader says it
as the window opens and nothing is announced on top (GATE-13); each row is the
entry's description, or the start of its text, with its group. Enter types the
chosen entry where the trigger was typed, through the same "only where you
started" check as a fill-in form; Escape types nothing.

:class:`InkwellTriggerChoiceMixin` is the expansion service's half, on the
Inkwell frame beside :class:`quill.ui.inkwell_expansion.InkwellExpansionMixin`.

Hardened dialog (A11Y-4): exposes ``show()`` and ``close()``.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import wx

from quill.core.abbreviations import Abbreviation
from quill.ui.dialog_contract import apply_listbox_activation, apply_modal_ids
from quill.ui.dpi import dip_size

__all__ = ["InkwellTriggerChoiceMixin", "TriggerChoiceDialog", "choice_row", "choice_title"]


def choice_title(trigger: str, count: int) -> str:
    """ "sig: 3 choices" -- the window's title, and so the sentence said."""
    return f"{trigger}: {count} choices"


def choice_row(entry: Abbreviation) -> str:
    """One row: what the entry is, then its group when it has one."""
    first = " ".join(entry.expansion.split("\n", 1)[0].split())
    name = (
        entry.description or (first[:60] + ("..." if len(first) > 60 else "")) or entry.abbreviation
    )
    return f"{name}, {entry.category}" if entry.category else name


class TriggerChoiceDialog:
    """The entries one trigger names; OK types the chosen one."""

    def __init__(self, parent: object, trigger: str, entries: Sequence[Abbreviation]) -> None:
        self.entries = list(entries)
        self.dialog = wx.Dialog(
            parent, title=choice_title(trigger, len(self.entries)), style=wx.DEFAULT_DIALOG_STYLE
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 380, 260))
        self.dialog.SetHelpText(
            f"{trigger} belongs to more than one abbreviation. Choose the one to type "
            "and press Enter; Escape types nothing."
        )
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self.dialog, label=f"&Type which {trigger}:"), 0, wx.ALL, 8)
        self.list = wx.ListBox(self.dialog, choices=[choice_row(e) for e in self.entries])
        self.list.SetName(f"Type which {trigger}")
        self.list.SetHelpText(
            "Each abbreviation this trigger belongs to, by its description or the start "
            "of its text, with its group. Enter types the selected one where you were "
            "typing; Escape types nothing."
        )
        root.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        buttons = self.dialog.CreateButtonSizer(wx.OK | wx.CANCEL)
        if buttons is not None:
            ok = self.dialog.FindWindowById(wx.ID_OK)
            if ok is not None:
                ok.SetLabel("Type")
                ok.SetDefault()
            root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        self.dialog.SetSizer(root)
        self.dialog.Layout()
        apply_modal_ids(
            self.dialog, affirmative_id=wx.ID_OK, affirmative_label="Type", cancel_id=wx.ID_CANCEL
        )
        apply_listbox_activation(self.list, lambda _e: self.dialog.EndModal(wx.ID_OK))
        if self.entries:
            self.list.SetSelection(0)
        self.list.SetFocus()

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()

    @property
    def chosen(self) -> Abbreviation | None:
        index = self.list.GetSelection()
        return self.entries[index] if 0 <= index < len(self.entries) else None


def choose_entry(
    parent: object,
    trigger: str,
    entries: Sequence[Abbreviation],
    show_modal: Callable[[Any, str], int],
) -> Abbreviation | None:
    """The entry chosen, or ``None`` for Escape."""
    dialog = TriggerChoiceDialog(parent, trigger, entries)
    try:
        result = show_modal(dialog.dialog, choice_title(trigger, len(dialog.entries)))
        return dialog.chosen if result == wx.ID_OK else None
    finally:
        dialog.close()


class InkwellTriggerChoiceMixin:
    """On the Inkwell frame: ask which entry, then expand it like a form would."""

    frame: Any
    _hook: Any

    def _choose_and_expand(self, match: Any) -> None:
        """UI thread: ask which of *match*'s choices, then type it there."""
        from quill.core.expansion.destination import MOVED_REASON, UNREADABLE_REASON
        from quill.core.expansion.matcher import match_entry
        from quill.core.expansion.triggers import TriggerHit

        # The field the trigger was typed in, before the list takes the focus.
        start = self._destination_now()  # type: ignore[attr-defined]
        if start is None:
            self._say_failure(f"Not expanded, because {UNREADABLE_REASON}.")  # type: ignore[attr-defined]
            return
        if match.target_window and start.window_handle != match.target_window:
            self._say_failure(f"Not expanded, because {MOVED_REASON}.")  # type: ignore[attr-defined]
            return
        self._play_waiting()  # type: ignore[attr-defined]
        entry = choose_entry(self.frame, match.typed, match.choices, self._show_modal_dialog)  # type: ignore[attr-defined]
        if entry is None:
            return  # Escape: nothing typed, the trigger stays as it was
        chosen = match_entry(
            entry,
            TriggerHit(entry, 0, match.typed),
            self._current_library(),  # type: ignore[attr-defined]
            self._clipboard_text,  # type: ignore[attr-defined]
            trigger_char=match.trigger_char or None,
        )
        if chosen is None:
            return
        chosen.backspace_count = match.backspace_count
        chosen.target_window = match.target_window
        self._expand_with_fields(chosen, start=start)  # type: ignore[attr-defined]
