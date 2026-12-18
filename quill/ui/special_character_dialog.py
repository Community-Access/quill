"""Insert Special Character: one picker, both editors.

Three hundred and fifty characters is past the size a plain list works at. Forty
rows you arrow through; three hundred and fifty you get lost in, and the ones
that sound alike -- four spaces, two hyphens that are not hyphens, twenty-four
letters "with acute" -- are exactly the ones a listener cannot skim past. So
this is the shape the emoji picker already proved
(:mod:`quill.ui.main_frame_emoji_picker`): **search across everything, or browse
one group**, with a description of whatever row you are on.

What is deliberate here:

* **The search box is also the code-point prompt.** Typing ``2014``, ``U+2014``
  or ``d8212`` puts the em dash at the top of the results, and a code point in
  no group at all still resolves to its character -- so the picker reaches every
  character Unicode has, and the separate "type a code point" prompt this
  command used to be is gone rather than bolted on beside it.
* **A Character column, and a Code point column beside it.** Half the catalogue
  has no glyph, so the character column shows a speakable stand-in for those
  (:func:`quill.core.char_describe.display_glyph`), and the code point is what
  tells "Thin space" from "Hair space" when the name is all a listener has.
* **The description updates on every selection, not on demand.** It is the same
  text Describe Character gives for the character once it is in the document, so
  choosing one and then inspecting it later answer in the same words.
* **Only the search summary is announced.** Wait for a typing pause and
  cancel when focus leaves Search. The list speaks its own selected row.

Shared rather than duplicated, because "QUILL Lite may never be ahead of QUILL":
one dialog, one catalogue, and neither editor can offer a character the other
cannot.
"""

from __future__ import annotations

from collections.abc import Callable

import wx

from quill.core import special_characters as catalogue
from quill.ui.dialog_contract import apply_modal_ids, set_accessible_name, show_modal_dialog
from quill.ui.dpi import dip, dip_size
from quill.ui.virtual_list import virtual_report_list

__all__ = ["SpecialCharacterDialog", "choose_special_character"]

TITLE = "Insert Special Character"

_PAD = 8


class SpecialCharacterDialog:
    """The picker. :meth:`show` returns the chosen character, or ``None``."""

    def __init__(
        self,
        parent: wx.Window,
        *,
        announce_cb: Callable[[str], None] | None = None,
    ) -> None:
        self._categories = catalogue.list_categories()
        self._rows: list[catalogue.SpecialCharacter] = []
        self._announce = announce_cb or (lambda _message: None)
        # Whether the last fill was empty, so "nothing matched" is said once on
        # the way into that state rather than on every further keystroke.
        self._was_empty = False
        self._summary_timer: wx.CallLater | None = None

        self.dialog = wx.Dialog(
            parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 640, 460))
        panel = wx.Panel(self.dialog)
        root = wx.BoxSizer(wx.VERTICAL)

        # Each label is constructed immediately before the control it names:
        # Windows screen readers take a control's accessible name from the
        # static text built directly before it, and getting that order wrong is
        # silent -- the control still appears, announced as "edit" with no name.
        search_label = wx.StaticText(panel, label="&Search by name or code point:")
        self._search = wx.TextCtrl(panel, style=wx.TE_PROCESS_ENTER)
        set_accessible_name(self._search, "Search by name or code point")
        self._search.SetHelpText(catalogue.SEARCH_HELP)
        root.Add(search_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self._search, 0, wx.EXPAND | wx.ALL, _PAD)

        body = wx.BoxSizer(wx.HORIZONTAL)

        group_col = wx.BoxSizer(wx.VERTICAL)
        group_label = wx.StaticText(panel, label="&Group")
        self._groups = wx.ListBox(panel, choices=self._categories)
        set_accessible_name(self._groups, "Group")
        self._groups.SetHelpText(
            "The kinds of character this picker carries: whitespace, dashes, quotes, "
            "invisibles, typography, marks, currency, maths, fractions, superscripts, "
            "arrows, accented letters, Greek, and punctuation from other languages. "
            "Choose one to see its characters. Searching overrides the group until you "
            "clear the search box."
        )
        group_col.Add(group_label, 0, wx.BOTTOM, 4)
        group_col.Add(self._groups, 1, wx.EXPAND)
        body.Add(group_col, 1, wx.EXPAND | wx.RIGHT, _PAD)

        list_col = wx.BoxSizer(wx.VERTICAL)
        list_label = wx.StaticText(panel, label="&Characters")
        # Virtual: 357 characters cost 154 ms to re-insert on every keystroke
        # of a live search. See quill/ui/virtual_list.py.
        self._results = virtual_report_list(wx, panel, self._result_cell, style=wx.LC_SINGLE_SEL)
        set_accessible_name(self._results, "Characters")
        self._results.SetHelpText(
            "The characters in the group you chose, or the ones your search found. "
            "Arrow through them to hear each one described, and press Enter to put the "
            "one you are on into the document at the cursor."
        )
        self._results.InsertColumn(0, "Character", width=dip(self._results, 90))
        self._results.InsertColumn(1, "Name", width=dip(self._results, 300))
        self._results.InsertColumn(2, "Code point", width=dip(self._results, 100))
        list_col.Add(list_label, 0, wx.BOTTOM, 4)
        list_col.Add(self._results, 1, wx.EXPAND)
        body.Add(list_col, 2, wx.EXPAND)

        root.Add(body, 3, wx.EXPAND | wx.LEFT | wx.RIGHT, _PAD)

        detail_label = wx.StaticText(panel, label="&Description")
        self._detail = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
        set_accessible_name(self._detail, "Description")
        self._detail.SetHelpText(
            "Everything known about the character you are on: its name, its code point "
            "in hexadecimal and decimal, what kind of character it is, and a note for "
            "the ones that are easy to miss in a document."
        )
        root.Add(detail_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self._detail, 1, wx.EXPAND | wx.ALL, _PAD)

        # Keep the same summary available visually and on demand.
        self._status = wx.StaticText(panel, label="")
        set_accessible_name(self._status, "Status")
        root.Add(self._status, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, _PAD)

        # Built by hand rather than with ``CreateStdDialogButtonSizer``, because
        # that makes the buttons children of the *dialog* while every other
        # control here is a child of the panel -- and a sizer set on the panel
        # holding a window parented elsewhere is a wx assertion, not a layout
        # quirk. It fired during construction, so the picker never appeared at
        # all: Insert Special Character was a keystroke that did nothing in both
        # editors. ``apply_modal_ids`` still finds these by id, since
        # ``FindWindowById`` walks the whole window tree.
        ok_button = wx.Button(panel, wx.ID_OK)
        cancel_button = wx.Button(panel, wx.ID_CANCEL)
        buttons = wx.StdDialogButtonSizer()
        buttons.AddButton(ok_button)
        buttons.AddButton(cancel_button)
        buttons.Realize()
        ok_button.SetDefault()
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, _PAD)

        panel.SetSizer(root)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        self.dialog.SetSizer(outer)
        self.dialog.SetSize(dip_size(self.dialog, 760, 560))

        self._search.Bind(wx.EVT_TEXT, self._on_search)
        self._search.Bind(wx.EVT_TEXT_ENTER, self._on_search_enter)
        self._search.Bind(wx.EVT_KILL_FOCUS, self._on_search_blur)
        self._search.Bind(wx.EVT_WINDOW_DESTROY, self._on_search_blur)
        self._groups.Bind(wx.EVT_LISTBOX, self._on_group)
        self._results.Bind(wx.EVT_LIST_ITEM_SELECTED, self._on_selected)
        self._results.Bind(wx.EVT_LIST_ITEM_ACTIVATED, self._on_activated)

        if self._categories:
            self._groups.SetSelection(0)
            self._show(catalogue.list_by_category(self._categories[0]))

    # ------------------------------------------------------------------ #
    # Showing it
    # ------------------------------------------------------------------ #

    def show(self) -> str | None:
        """Run the dialog. Returns the chosen character, or ``None``."""
        apply_modal_ids(
            self.dialog,
            affirmative_id=wx.ID_OK,
            affirmative_label="Insert",
            cancel_id=wx.ID_CANCEL,
        )
        # Focus starts in the search box, which is the fastest route for anybody
        # who knows what they want, and one Shift+Tab from the group list for
        # anybody who wants to look around instead.
        self._search.SetFocus()
        try:
            if show_modal_dialog(self.dialog, TITLE) != wx.ID_OK:
                return None
            return self._selected_char()
        finally:
            self._cancel_summary()
            self.dialog.Destroy()

    # ------------------------------------------------------------------ #
    # Filling the list
    # ------------------------------------------------------------------ #

    def _result_cell(self, index: int, column: int) -> str:
        """One cell, asked for while the control is drawing that row."""
        if not (0 <= index < len(self._rows)):
            return ""
        row = self._rows[index]
        if column == 0:
            return row.display
        return row.name if column == 1 else row.code_point

    def _show(self, rows: list[catalogue.SpecialCharacter], *, status: str = "") -> None:
        self._rows = rows
        self._results.set_rows(len(rows))
        self._status.SetLabel(status or self._count_text(len(rows)))
        self._detail.SetValue("")
        if rows:
            self._results.Select(0)
            self._results.Focus(0)

    @staticmethod
    def _count_text(count: int) -> str:
        noun = "character" if count == 1 else "characters"
        return (
            f"{count} {noun}." if count else "Nothing matched. Try part of a name, or a code point."
        )

    def _selected_char(self) -> str | None:
        index = self._results.GetFirstSelected()
        if 0 <= index < len(self._rows):
            return self._rows[index].char
        return None

    # ------------------------------------------------------------------ #
    # Events
    # ------------------------------------------------------------------ #

    def _cancel_summary(self) -> None:
        if self._summary_timer is not None:
            self._summary_timer.Stop()
            self._summary_timer = None

    def _on_search_blur(self, event: wx.Event) -> None:
        self._cancel_summary()
        self._was_empty = False
        event.Skip()

    def _say_summary(self) -> None:
        if self._summary_timer is None:
            return
        self._summary_timer = None
        if wx.Window.FindFocus() is not self._search:
            return
        if self._rows or not self._was_empty:
            self._was_empty = not self._rows
            self._announce(self._count_text(len(self._rows)))

    def _on_search(self, _event: wx.CommandEvent) -> None:
        self._cancel_summary()
        query = self._search.GetValue().strip()
        if query:
            self._show(catalogue.search(query))
        else:
            selection = self._groups.GetSelection()
            index = selection if selection != wx.NOT_FOUND else 0
            self._show(
                catalogue.list_by_category(self._categories[index]) if self._categories else []
            )
        self._summary_timer = wx.CallLater(250, self._say_summary)

    def _apply_search(self) -> None:
        """Apply the current search immediately and announce its result.

        The text event schedules the spoken summary; direct Enter/test callers
        use this synchronous path so search state and announcements are exact
        without waiting for a timer.
        """
        self._cancel_summary()
        query = self._search.GetValue().strip()
        if query:
            self._show(catalogue.search(query))
        else:
            selection = self._groups.GetSelection()
            index = selection if selection != wx.NOT_FOUND else 0
            self._show(
                catalogue.list_by_category(self._categories[index]) if self._categories else []
            )
        count = len(self._rows)
        if count == 1:
            self._announce("1 character found.")
        elif count == 0:
            self._announce("No matches.")
        else:
            self._announce(f"{count} characters found.")

    def _on_search_enter(self, _event: wx.CommandEvent) -> None:
        """Enter in the search box moves to the results rather than accepting.

        Accepting would insert whatever happened to be first, which for a
        half-typed query is a character the user has not heard named yet.
        """
        self._cancel_summary()
        self._on_search(_event)
        if self._rows:
            self._results.SetFocus()

    def _on_group(self, _event: wx.CommandEvent) -> None:
        # A live search stays in charge until the box is cleared: changing the
        # group under a search would silently answer a question nobody asked.
        if self._search.GetValue().strip():
            return
        selection = self._groups.GetSelection()
        if selection != wx.NOT_FOUND:
            self._show(catalogue.list_by_category(self._categories[selection]))

    def _on_selected(self, event: wx.ListEvent) -> None:
        index = int(event.GetIndex())
        if 0 <= index < len(self._rows):
            self._detail.SetValue(catalogue.describe(self._rows[index]).detail)

    def _on_activated(self, _event: wx.ListEvent) -> None:
        if self._selected_char() is not None:
            self.dialog.EndModal(wx.ID_OK)


def choose_special_character(
    parent: wx.Window,
    *,
    announce_cb: Callable[[str], None] | None = None,
) -> str | None:
    """Open the picker over *parent*. Returns the chosen character, or ``None``.

    The one entry point both editors call, so neither can drift into its own
    arrangement of the same list. *announce_cb* is the host's own announcer, so
    the one thing this window has to speak reaches the same bridge as the rest
    of the app rather than a second one of its own.
    """
    return SpecialCharacterDialog(parent, announce_cb=announce_cb).show()
