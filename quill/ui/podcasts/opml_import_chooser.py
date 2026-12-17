"""The podcast chooser inside Import OPML: which shows the import brings in.

Built into the import window rather than a step before it, so importing
everything stays one keystroke -- the list has focus when the window opens,
every new show starts included, and Enter imports. Everything else is there
for the listener who wants less:

- **A plain list whose rows say their own state** ("Included: Accessible
  Podcast, in Tech"; "Left out: ..."). No check boxes: those read badly in a
  list with JAWS and NVDA, and a row that carries its state in its text reads
  the same everywhere, braille included.
- **Space** includes or leaves out the focused row. **Ctrl+A** includes every
  row shown, **Ctrl+Shift+A** leaves them all out, and the buttons below do
  the same, plus Invert. Typing a letter jumps to the next title starting
  with it -- the row's state word would otherwise swallow first-letter
  navigation.
- **Filter podcasts** narrows the list as you type (title, folder or
  address; every word must match). The count is spoken once typing pauses,
  never on every keystroke. Down Arrow goes into the list, and Escape clears
  a filter before it ever closes the window.
- **Folder** narrows the list to one folder of the file, so a whole folder is
  left out in two steps. Shown only when the file has folders.

Every change speaks its outcome with the count of the whole import ("Left
out. 139 of 140 included."), through the window's announcer, which brailles
what it speaks. The model is :mod:`quill.core.podcasts.opml_choice`.
"""

from __future__ import annotations

from collections.abc import Callable
from time import monotonic
from typing import Any

from quill.core.counted import plural
from quill.core.podcasts.opml_choice import ImportChoice, folder_label
from quill.core.podcasts.opml_import import ImportPlan
from quill.ui.dialog_contract import set_accessible_name
from quill.ui.dpi import dip_size

__all__ = ["ImportChooser"]

#: How long typing must pause before the filter's count is spoken.
FILTER_SPEAK_DELAY_MS = 700
#: Letters typed within this many seconds of each other build one search.
_TYPE_AHEAD_SECONDS = 1.0
_ALL_FOLDERS = "All folders"
#: How long an outcome waits for the reader to re-read a row that changed.
_AFTER_REREAD_MS = 150


class ImportChooser:
    """The summary, filter, folder, list and bulk buttons of the import window."""

    def __init__(
        self,
        panel: Any,
        sizer: Any,
        *,
        announce: Callable[[str], None],
        on_changed: Callable[[], None],
        on_import: Callable[[], None],
    ) -> None:
        import wx

        self._wx = wx
        self._announce = announce
        self._on_changed = on_changed
        self._on_import = on_import
        self.choice: ImportChoice | None = None
        self._speak_later: Any = None
        self._typed = ""
        self._typed_at = 0.0
        self._folders: list[tuple[str, ...] | None] = [None]
        self._sizer = sizer
        #: Set once the import starts: the list stays readable, but fixed.
        self.locked = False
        #: Set once the import has finished, for the sentence a locked list says.
        self.imported = False
        self._said_later: Any = None
        flags = wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM

        self.summary = wx.StaticText(panel, label="Reading the podcasts in this file...")
        self.summary.SetHelpText(
            "What Import will do right now: how many podcasts it brings in, of how "
            "many, and into how many folders. It always counts the whole file, "
            "even while the list is filtered."
        )
        sizer.Add(self.summary, 0, flags, 10)

        filter_label = wx.StaticText(panel, label="&Filter podcasts:")
        sizer.Add(filter_label, 0, wx.LEFT | wx.RIGHT, 10)
        self.filter = wx.TextCtrl(panel)
        set_accessible_name(self.filter, "Filter podcasts")
        self.filter.SetHelpText(
            "Type words from a title, a folder or an address to narrow the list; "
            "every word must match. The number of matches is spoken when you pause. "
            "Down Arrow moves into the list. Include All, Leave All Out and Invert "
            "then act on exactly the podcasts shown. Escape clears the filter."
        )
        sizer.Add(self.filter, 0, flags, 10)

        self._folder_label = wx.StaticText(panel, label="Fol&der:")
        sizer.Add(self._folder_label, 0, wx.LEFT | wx.RIGHT, 10)
        self.folder = wx.Choice(panel, choices=[_ALL_FOLDERS])
        self.folder.SetSelection(0)
        set_accessible_name(self.folder, "Folder")
        self.folder.SetHelpText(
            "Show only the podcasts in one folder of the file, and the folders inside "
            "it. Then Leave All Out leaves the whole folder out, or Include All brings "
            "it back."
        )
        sizer.Add(self.folder, 0, flags, 10)

        sizer.Add(
            wx.StaticText(panel, label="&Podcasts in this file:"),
            0,
            wx.LEFT | wx.RIGHT,
            10,
        )
        self.list = wx.ListBox(panel, size=dip_size(panel, 520, 200))
        set_accessible_name(self.list, "Podcasts in this file")
        self.list.SetHelpText(
            "Every podcast in the file. Each row says whether it is included or left "
            "out. Space switches the focused podcast, Ctrl+A includes every podcast "
            "shown and Ctrl+Shift+A leaves them all out. Typing a letter jumps to a "
            "title (the start of a title, up to its first space). Enter imports what is "
            "included. Shows you already follow start left out; including one files it "
            "into the file's folder too."
        )
        sizer.Add(self.list, 1, flags, 10)

        row = wx.BoxSizer(wx.HORIZONTAL)
        self.include_btn = wx.Button(panel, label="Include &All")
        self.include_btn.SetHelpText(
            "Include every podcast shown in the list. While the list is filtered, "
            "only the podcasts shown."
        )
        self.leave_btn = wx.Button(panel, label="&Leave All Out")
        self.leave_btn.SetHelpText(
            "Leave out every podcast shown in the list. While the list is filtered, "
            "only the podcasts shown."
        )
        self.invert_btn = wx.Button(panel, label="In&vert")
        self.invert_btn.SetHelpText(
            "Include what is left out and leave out what is included, for the "
            "podcasts shown in the list."
        )
        for button in (self.include_btn, self.leave_btn, self.invert_btn):
            row.Add(button, 0, wx.RIGHT, 6)
        sizer.Add(row, 0, flags, 10)

        self.filter.Bind(wx.EVT_TEXT, self._on_filter_text)
        self.filter.Bind(wx.EVT_CHAR_HOOK, self._on_filter_key)
        self.folder.Bind(wx.EVT_CHOICE, self._on_folder)
        self.list.Bind(wx.EVT_CHAR_HOOK, self._on_list_key)
        self.list.Bind(wx.EVT_CHAR, self._on_list_char)
        self.list.Bind(wx.EVT_LISTBOX_DCLICK, lambda _e: self.toggle_focused())
        self.include_btn.Bind(wx.EVT_BUTTON, lambda _e: self.set_shown(True))
        self.leave_btn.Bind(wx.EVT_BUTTON, lambda _e: self.set_shown(False))
        self.invert_btn.Bind(wx.EVT_BUTTON, lambda _e: self.invert())
        self._show_folder(False)
        self.enable(False)

    # -- loading --------------------------------------------------------------

    def load(self, plan: ImportPlan | None) -> None:
        """Show a fresh plan's podcasts, all new ones included; None empties it."""
        self.choice = ImportChoice(plan) if plan is not None else None
        self.locked = False
        self.imported = False
        self._cancel_speech()
        self.filter.ChangeValue("")
        choices = self.choice.folder_choices() if self.choice else []
        self._folders = [None, *(path for path, _count in choices)]
        self.folder.Set([
            _ALL_FOLDERS,
            *(f"{folder_label(path)}, {plural(count, 'podcast')}" for path, count in choices),
        ])
        self.folder.SetSelection(0)
        self._show_folder(bool(choices))
        self._fill(keep=0)
        self.enable(self.choice is not None and bool(self.choice.rows))
        if self.choice is None:
            self.summary.SetLabel("Reading the podcasts in this file...")
        self._changed()

    def first_sentence(self) -> str:
        """Said once the list arrives: what is there, and the one-key default."""
        choice = self.choice
        if choice is None or not choice.rows:
            return self.summary.GetLabel()
        if not choice.new_total:
            return choice.summary()
        return f"{choice.summary()} Enter imports; Space leaves one out."

    def enable(self, on: bool) -> None:
        """Enable the controls that change the choice.

        The list itself stays enabled throughout: it has focus when the window
        opens, before the file is read, and a disabled control cannot take it.
        Once the import starts it is :attr:`locked` instead -- still readable.
        """
        for control in (
            self.filter,
            self.folder,
            self.include_btn,
            self.leave_btn,
            self.invert_btn,
        ):
            control.Enable(on)

    def _show_folder(self, shown: bool) -> None:
        self._folder_label.Show(shown)
        self.folder.Show(shown)
        self._sizer.Layout()

    # -- list -----------------------------------------------------------------

    def _fill(self, *, keep: int | None = None) -> None:
        choice = self.choice
        rows = choice.rows_text() if choice else []
        self.list.Freeze()
        try:
            self.list.Set(rows)
            if rows:
                index = 0 if keep is None else max(0, min(keep, len(rows) - 1))
                self.list.SetSelection(index)
        finally:
            self.list.Thaw()

    def _focused_row(self) -> int | None:
        choice = self.choice
        position = self.list.GetSelection()
        if choice is None or not 0 <= position < len(choice.visible):
            return None
        return choice.visible[position]

    def lock(self) -> None:
        """The import has started: the choice is fixed, the list still reads."""
        self.locked = True
        self.enable(False)

    def _refuse_when_locked(self) -> bool:
        if self.locked:
            self._announce(
                "This file has been imported; the list is read-only now."
                if self.imported
                else "The import has started, so this choice is fixed."
            )
        return self.locked

    def say_soon(self, text: str) -> None:
        """Speak *text* once the reader has re-read the row that just changed.

        ``SetString`` and ``SetSelection`` make the list box fire a focus event
        on the row, and NVDA cancels speech on focus: an outcome sent at once
        is cut off by the re-read, or talks over it. A beat later it follows.
        """
        if self._said_later is not None:
            self._said_later.Stop()
        self._said_later = self._wx.CallLater(_AFTER_REREAD_MS, self._announce, text)

    def toggle_focused(self) -> None:
        choice = self.choice
        index = self._focused_row()
        if choice is None or index is None or self._refuse_when_locked():
            return
        self._typed = ""  # Space ends a type-ahead search (it never joins one)
        said = choice.toggle(index)
        text = choice.rows[index].text()
        position = self.list.GetSelection()
        if self.list.GetString(position) != text:
            self.list.SetString(position, text)
        self._changed()
        self.say_soon(said)

    def set_shown(self, included: bool) -> None:
        if self.choice is None or not self.choice.visible or self._refuse_when_locked():
            return
        said = self.choice.set_shown(included)
        self._refresh_rows()
        self.say_soon(said)

    def invert(self) -> None:
        if self.choice is None or not self.choice.visible or self._refuse_when_locked():
            return
        said = self.choice.invert_shown()
        self._refresh_rows()
        self.say_soon(said)

    def _refresh_rows(self) -> None:
        choice = self.choice
        if choice is None:
            return
        self.list.Freeze()
        try:
            for position, text in enumerate(choice.rows_text()):
                if self.list.GetString(position) != text:
                    self.list.SetString(position, text)
        finally:
            self.list.Thaw()
        self._changed()

    def _changed(self) -> None:
        choice = self.choice
        if choice is not None:
            self.summary.SetLabel(choice.summary())
            filtered = choice.filtered
            self.include_btn.SetLabel("Include &All These" if filtered else "Include &All")
            self.leave_btn.SetLabel("&Leave All These Out" if filtered else "&Leave All Out")
            self.invert_btn.SetLabel("In&vert These" if filtered else "In&vert")
        self._on_changed()

    def _on_list_key(self, event: Any) -> None:
        wx = self._wx
        key = event.GetKeyCode()
        ctrl = event.ControlDown() and not event.AltDown()
        if key == wx.WXK_SPACE and not event.HasAnyModifiers():
            self.toggle_focused()
            return
        if key == ord("A") and ctrl:
            self.set_shown(not event.ShiftDown())
            return
        if key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER) and not event.HasAnyModifiers():
            if not self._refuse_when_locked():
                self._on_import()
            return
        event.Skip()

    def _on_list_char(self, event: Any) -> None:
        """Typing jumps to a title: the rows' state word hides native type-ahead."""
        code = event.GetUnicodeKey()
        choice = self.choice
        if (
            choice is None
            or event.HasAnyModifiers()
            or code in (self._wx.WXK_NONE, self._wx.WXK_SPACE)
            or code < 32
        ):
            event.Skip()
            return
        now = monotonic()
        self._typed = (self._typed if now - self._typed_at < _TYPE_AHEAD_SECONDS else "") + chr(
            code
        ).casefold()
        self._typed_at = now
        visible = choice.visible
        start = self.list.GetSelection()
        # A repeated single letter walks on to the next match; a longer
        # prefix keeps the current row if it still matches.
        first = start + 1 if len(self._typed) == 1 else max(0, start)
        for step in range(len(visible)):
            position = (first + step) % len(visible)
            if choice.rows[visible[position]].title.casefold().startswith(self._typed):
                if position != start:
                    self.list.SetSelection(position)
                return

    # -- filter ---------------------------------------------------------------

    def _on_filter_text(self, _event: Any) -> None:
        if self.choice is None:
            return
        self.choice.set_filter(self.filter.GetValue())
        self._fill(keep=0)
        self._changed()
        self._schedule_count()

    def _schedule_count(self) -> None:
        if self._speak_later is not None and self._speak_later.IsRunning():
            self._speak_later.Restart(FILTER_SPEAK_DELAY_MS)
            return
        self._speak_later = self._wx.CallLater(FILTER_SPEAK_DELAY_MS, self._say_count)

    def _cancel_speech(self) -> None:
        if self._speak_later is not None:
            self._speak_later.Stop()
            self._speak_later = None
        if self._said_later is not None:
            self._said_later.Stop()
            self._said_later = None

    def _say_count(self) -> None:
        self._speak_later = None
        if self.choice is not None:
            self._announce(self.choice.filter_sentence())

    def _on_filter_key(self, event: Any) -> None:
        wx = self._wx
        key = event.GetKeyCode()
        if event.HasAnyModifiers():
            event.Skip()
            return
        if key == wx.WXK_ESCAPE and self.filter.GetValue():
            self.clear_filter()
            return
        if key in (wx.WXK_DOWN, wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            if self.list.GetCount():
                # The rows the listener lands on say what the filter found; a
                # count still pending would only talk over the first of them.
                if self._speak_later is not None:
                    self._speak_later.Stop()
                    self._speak_later = None
                if self.list.GetSelection() < 0:
                    self.list.SetSelection(0)
                self.list.SetFocus()
            elif self.choice is not None:
                self._announce(self.choice.filter_sentence())
            return
        event.Skip()

    def clear_filter(self) -> None:
        if self.choice is None:
            return
        self._cancel_speech()
        self.filter.ChangeValue("")
        self.choice.set_filter("")
        self._fill(keep=0)
        self._changed()
        self._announce("Filter cleared. " + self.choice.filter_sentence())

    def _on_folder(self, _event: Any) -> None:
        # Silent: each folder's row already says how many podcasts it holds,
        # and the reader speaks the row as it is chosen (GATE-13).
        if self.choice is None:
            return
        position = self.folder.GetSelection()
        folder = self._folders[position] if 0 <= position < len(self._folders) else None
        self.choice.set_folder(folder)
        self._fill(keep=0)
        self._changed()
