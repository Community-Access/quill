"""Suggest Abbreviations: review what the AI proposed, and add only what you check.

The same module holds the other way Inkwell suggests abbreviations, from your
own typing (section 19, IW-SUG-5 and IW-SUG-7): :class:`TypingSuggestionsDialog`,
at the end.

codex.md 6.12 and 10E.10. Every proposal is one check box, "abbreviation,
expands to ...", and **every box starts cleared**: an abbreviation is added
only because somebody checked it. Individual check boxes rather than a check
list, because a check list does not say whether a row is checked as you arrow
through it (A11Y-SR-1); each check box says its own state when it gets focus.

OK adds the checked ones (the caller saves them through the library's own save
path); Cancel, Escape and closing add nothing.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.ui.dialog_contract import apply_modal_ids, bind_close_button
from quill.ui.dpi import dip, dip_size

__all__ = [
    "SUGGEST_TITLE",
    "TYPING_TITLE",
    "SuggestionsDialog",
    "TypingSuggestionsDialog",
    "proposal_label",
    "suggestion_label",
]

SUGGEST_TITLE = "Suggest Abbreviations"
TYPING_TITLE = "Suggestions from Your Typing"


def proposal_label(abbreviation: str, expansion: str, *, limit: int = 120) -> str:
    """One proposal as its check box says it, on one line."""
    shown = " ".join(expansion.split())
    if len(shown) > limit:
        shown = shown[: limit - 3].rstrip() + "..."
    # A literal ampersand, never an access key.
    return f"{abbreviation}, expands to {shown}".replace("&", "&&")


class SuggestionsDialog(wx.Dialog):
    """One cleared check box per proposal; OK adds the checked ones."""

    def __init__(self, parent: wx.Window | None, proposals: list[tuple[str, str]]) -> None:
        super().__init__(
            parent,
            title="Suggest Abbreviations",
            size=dip_size(parent, 560, 420),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._proposals = list(proposals)
        root = wx.BoxSizer(wx.VERTICAL)

        count = len(self._proposals)
        noun = "abbreviation" if count == 1 else "abbreviations"
        intro = wx.StaticText(
            self,
            label=(
                f"The AI suggested {count} {noun}. Check the ones to add; "
                "nothing is added unless you check it."
            ),
        )
        root.Add(intro, 0, wx.ALL, dip(self, 10))

        scroller = wx.ScrolledWindow(self, style=wx.VSCROLL | wx.TAB_TRAVERSAL)
        scroller.SetScrollRate(0, dip(self, 12))
        scroller.SetName("Suggested abbreviations")
        rows = wx.BoxSizer(wx.VERTICAL)
        self._boxes: list[wx.CheckBox] = []
        for abbreviation, expansion in self._proposals:
            box = wx.CheckBox(scroller, label=proposal_label(abbreviation, expansion))
            box.SetHelpText(
                "Check this to add the abbreviation to your library when you press OK. "
                "It starts cleared, so nothing the AI suggested is added unless you "
                "check it. You can change or delete it later in Manage Abbreviations."
            )
            box.SetValue(False)
            rows.Add(box, 0, wx.ALL, dip(self, 4))
            self._boxes.append(box)
        scroller.SetSizer(rows)
        root.Add(scroller, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, dip(self, 10))

        buttons = wx.StdDialogButtonSizer()
        ok = wx.Button(self, wx.ID_OK, label="OK")
        ok.SetHelpText(
            "Add the abbreviations you checked to your library, the same library "
            "QUILL expands from, and close. If none are checked, nothing is added."
        )
        cancel = wx.Button(self, wx.ID_CANCEL, label="Cancel")
        cancel.SetHelpText("Close without adding any of the suggested abbreviations.")
        buttons.AddButton(ok)
        buttons.AddButton(cancel)
        buttons.Realize()
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, dip(self, 10))

        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        bind_close_button(self, cancel, modeless=False)
        ok.SetDefault()
        self.SetSizer(root)
        if self._boxes:
            self._boxes[0].SetFocus()

    def checked(self) -> list[tuple[str, str]]:
        """The proposals whose boxes are checked, in the order shown."""
        return [
            proposal
            for proposal, box in zip(self._proposals, self._boxes, strict=True)
            if box.GetValue()
        ]


# -- suggestions from your typing (IW-SUG-5) ---------------------------------- #


def suggestion_label(text: str, count: int, program: str, *, limit: int = 120) -> str:
    """One suggestion as the list says it: the phrase, how often, and where."""
    shown = " ".join(text.split())
    if len(shown) > limit:
        shown = shown[: limit - 3].rstrip() + "..."
    times = "once" if count == 1 else f"{count} times"
    where = f", last in {program}" if program else ""
    return f"{shown}, typed {times}{where}"


class TypingSuggestionsDialog(wx.Dialog):
    """The phrases you type often: make one an abbreviation, or say no.

    A list (never check boxes in a list), the proposed short form in a box you
    can change, and three buttons that act on the selected phrase at once:
    Make Abbreviation, Not This One (never suggested again) and Not in This
    Program (Inkwell stops learning in the program it was typed in). Each
    action is handed to the caller, which says what happened; the row then
    leaves the list. Close and Escape change nothing more.
    """

    def __init__(
        self,
        parent: wx.Window | None,
        suggestions: list[Any],
        *,
        propose: Callable[[Any], str],
        make: Callable[[Any, str], bool],
        refuse: Callable[[Any], bool],
        not_here: Callable[[Any], bool],
    ) -> None:
        super().__init__(
            parent,
            title=TYPING_TITLE,
            size=dip_size(parent, 600, 440),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._rows = list(suggestions)
        self._propose = propose
        self._make = make
        self._refuse = refuse
        self._not_here = not_here
        gap = dip(self, 8)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(
            wx.StaticText(
                self,
                label=(
                    "Phrases you type often. Choose one, then Make Abbreviation, Not This "
                    "One, or Not in This Program. Nothing changes until you press one."
                ),
            ),
            0,
            wx.ALL,
            gap,
        )
        root.Add(wx.StaticText(self, label="&Suggestions:"), 0, wx.LEFT | wx.RIGHT, gap)
        self.list = wx.ListBox(self, choices=[self._label(row) for row in self._rows])
        self.list.SetName("Suggestions")
        self.list.SetHelpText(
            "The phrases Quill Inkwell noticed you typing at least five times in two "
            "weeks, the most often first, each with how many times and the program it "
            "was last typed in. Choose one; the abbreviation box below proposes a "
            "short form for it."
        )
        root.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
        root.Add(wx.StaticText(self, label="Abbre&viation:"), 0, wx.LEFT | wx.RIGHT | wx.TOP, gap)
        self.short = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        self.short.SetName("Abbreviation")
        self.short.SetHelpText(
            "The abbreviation Make Abbreviation adds for the selected phrase: the first "
            "letter of each word, which you can change. Enter makes it."
        )
        root.Add(self.short, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.make_button = wx.Button(self, label="&Make Abbreviation")
        self.make_button.SetHelpText(
            "Add the abbreviation in the box for the selected phrase to your library, the "
            "one QUILL shares. The phrase is not suggested again."
        )
        self.refuse_button = wx.Button(self, label="&Not This One")
        self.refuse_button.SetHelpText(
            "Never suggest the selected phrase again. Only a scrambled number is kept, "
            "so Inkwell remembers the answer without keeping the words."
        )
        self.not_here_button = wx.Button(self, label="Not in This &Program")
        self.not_here_button.SetHelpText(
            "Stop learning from your typing in the program the selected phrase was typed "
            "in, and forget the phrase. Preferences, Suggestions, changes the list of "
            "programs later."
        )
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Close the suggestions. Anything not answered stays for next time.")
        for button in (self.make_button, self.refuse_button, self.not_here_button):
            row.Add(button, 0, wx.RIGHT, dip(self, 6))
        row.Add(close, 0)
        root.Add(row, 0, wx.ALL, gap)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        bind_close_button(self, close, modeless=False)
        self.SetSizer(root)
        self.list.Bind(wx.EVT_LISTBOX, lambda _e: self._sync())
        self.short.Bind(wx.EVT_TEXT_ENTER, lambda _e: self.make_selected())
        self.make_button.Bind(wx.EVT_BUTTON, lambda _e: self.make_selected())
        self.refuse_button.Bind(wx.EVT_BUTTON, lambda _e: self.refuse_selected())
        self.not_here_button.Bind(wx.EVT_BUTTON, lambda _e: self.not_here_selected())
        if self._rows:
            self.list.SetSelection(0)
        self._sync()
        self.list.SetFocus()

    @staticmethod
    def _label(row: Any) -> str:
        return suggestion_label(row.text, row.count, row.program)

    def selected(self) -> Any:
        index = self.list.GetSelection()
        return self._rows[index] if 0 <= index < len(self._rows) else None

    def _sync(self) -> None:
        row = self.selected()
        self.short.ChangeValue(self._propose(row) if row is not None else "")
        for button in (self.make_button, self.refuse_button, self.not_here_button):
            button.Enable(row is not None)
        self.short.Enable(row is not None)

    def _remove(self, row: Any) -> None:
        index = self._rows.index(row)
        del self._rows[index]
        self.list.Delete(index)
        if self._rows:
            self.list.SetSelection(min(index, len(self._rows) - 1))
        self._sync()
        if not self._rows:
            close = self.FindWindow(wx.ID_CANCEL)
            if close is not None:
                close.SetFocus()

    def make_selected(self) -> bool:
        row = self.selected()
        if row is None or not self._make(row, self.short.GetValue().strip()):
            return False
        self._remove(row)
        return True

    def refuse_selected(self) -> bool:
        row = self.selected()
        if row is None or not self._refuse(row):
            return False
        self._remove(row)
        return True

    def not_here_selected(self) -> bool:
        row = self.selected()
        if row is None or not self._not_here(row):
            return False
        self._remove(row)
        return True
