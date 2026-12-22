"""The Edit menu's text commands: Undo, Redo, Cut, Copy, Paste, Delete, Select All.

A menu accelerator belongs to the whole window. Once Ctrl+C or Del is written
on a menu row, the key goes to that row and never reaches the focused control.
So every command here acts on the text control that has the focus, which in
this window is the recognized-text editor. Three keys also answer outside a
text box: Ctrl+V pastes a picture as a page, Del removes the page selected in
the page list, and Ctrl+Z undoes the last page arrangement (a removal, a move,
an insertion, a crop), which is what Scan says it will do after each one.

The rows show their real state while a menu is open and are enabled while it
is closed. A row disabled from a state worked out before the last selection
change would swallow the key, so each handler checks again when it runs.
"""

import wx

EDIT_KEYS = (
    "edit_undo",
    "edit_redo",
    "edit_cut",
    "edit_copy",
    "edit_paste",
    "edit_delete",
    "edit_select_all",
)


def focused_text():
    """The text control with the keyboard focus, or None."""
    focus = wx.Window.FindFocus()
    return focus if isinstance(focus, wx.TextEntry) else None


def delete_end(control, position):
    """Where one press of Delete at *position* stops: a character or a line break."""
    _ok, column, line = control.PositionToXY(position)
    units = control.GetLineText(line).encode("utf-16-le")
    if column * 2 >= len(units):
        # End of the line: the break is one position or two, by platform.
        following = control.XYToPosition(0, line + 1)
        return following if following > position else control.GetLastPosition()
    if wx.Platform != "__WXMSW__":
        return position + 1
    # wxMSW counts UTF-16 code units; a character outside the BMP is two.
    pair = 0xD8 <= units[column * 2 + 1] <= 0xDB
    return position + (2 if pair else 1)


def delete_forward(control):
    """What the Delete key does: remove the selection, else the next character."""
    start, end = control.GetSelection()
    if start == end:
        if start >= control.GetLastPosition():
            return False
        end = delete_end(control, start)
    control.Remove(start, end)
    return True


def undo_text(control):
    """Undo, remembering the text it left so Redo can tell nothing changed since."""
    control.Undo()
    control._scan_undone = control.GetValue()


def can_redo(control):
    """Redo only straight after Undo.

    A plain Windows edit control keeps one level of undo and answers Redo by
    undoing again, so without this Ctrl+Y would take back fresh typing.
    """
    undone = getattr(control, "_scan_undone", None)
    return undone is not None and undone == control.GetValue() and control.CanRedo()


def redo_text(control):
    control.Redo()
    control._scan_undone = None


def text_states(control):
    """What each Edit command can do in *control* now, by row key."""
    if control is None:
        return dict.fromkeys(EDIT_KEYS, False)
    editable = control.IsEditable()
    start, end = control.GetSelection()
    last = control.GetLastPosition()
    return {
        "edit_undo": editable and control.CanUndo(),
        "edit_redo": editable and can_redo(control),
        "edit_cut": editable and control.CanCut(),
        "edit_copy": control.CanCopy(),
        "edit_paste": editable and control.CanPaste(),
        "edit_delete": editable and (start != end or end < last),
        "edit_select_all": bool(last),
    }


ACTIONS = {
    "edit_undo": undo_text,
    "edit_redo": redo_text,
    "edit_cut": lambda control: control.Cut(),
    "edit_copy": lambda control: control.Copy(),
    "edit_paste": lambda control: control.Paste(),
    "edit_delete": delete_forward,
    "edit_select_all": lambda control: control.SelectAll(),
}


class EditCommands:
    def edit_commands(self):
        return [
            ("edit_undo", "&Undo\tCtrl+Z", self.undo),
            ("edit_redo", "&Redo\tCtrl+Y", lambda: self.edit_text("edit_redo")),
            None,
            ("edit_cut", "Cu&t\tCtrl+X", lambda: self.edit_text("edit_cut")),
            ("edit_copy", "&Copy\tCtrl+C", lambda: self.edit_text("edit_copy")),
            ("edit_paste", "&Paste\tCtrl+V", self.paste),
            ("edit_delete", "&Delete\tDel", self.delete),
            ("edit_select_all", "Select &All\tCtrl+A", lambda: self.edit_text("edit_select_all")),
        ]

    def edit_states(self):
        """The real state of each Edit row for the focused control.

        Outside a text box, Paste stays available when the clipboard holds a
        picture: it becomes a page (qs.md Part 6, item 5).
        """
        control = focused_text()
        states = text_states(control)
        if control is None and self.page_list_has_focus():
            states["edit_delete"] = getattr(self, "current", None) is not None
        if not states["edit_undo"] and self.page_undo_reachable(control):
            states["edit_undo"] = True
        if control is None and not states["edit_paste"]:
            has_picture = getattr(self, "clipboard_has_picture", None)
            states["edit_paste"] = bool(callable(has_picture) and has_picture())
        return states

    def paste(self):
        """Ctrl+V: text into a text box; anywhere else, a picture as a page."""
        if focused_text() is not None:
            self.edit_text("edit_paste")
            return
        paste_picture = getattr(self, "paste_picture", None)
        if callable(paste_picture):
            paste_picture()

    def delete(self):
        """Del: forward delete in a text box; in the page list, remove the page.

        The menu's Del accelerator takes the key before the focused control
        sees it, so the page list cannot answer Delete with a key handler of
        its own (found on the built copy, 2026-12-08). It answers here instead,
        as Paste does for a picture.
        """
        if focused_text() is not None:
            self.edit_text("edit_delete")
            return
        if self.page_list_has_focus():
            remove_page = getattr(self, "remove_page", None)
            if callable(remove_page):
                remove_page()

    def undo(self):
        """Ctrl+Z: undo typing in the text box; otherwise the last page arrangement.

        After Del removes a page Scan says Ctrl+Z brings it back, and the focus
        is in the page list, where there is no text to undo. Page > Arrange >
        Undo last arrangement has no key of its own (Ctrl+Z is this row's), so
        Ctrl+Z reaches it here: from the page list, or from nowhere in
        particular -- never from a text box someone can type in. Choosing a page
        clears the box's own undo, so "nothing to undo there" is the normal state
        after arrowing to a page, and falling through to the arrangement history
        took out a page inserted long before, unasked and unannounced (code
        review, 2026-12-09).
        """
        control = focused_text()
        if self.edit_text("edit_undo"):
            return
        if self.page_undo_reachable(control):
            self.undo_page_move()
            return
        say = getattr(self, "say", None)
        if callable(say):
            say("There is nothing to undo.")

    def page_undo_reachable(self, control):
        """Whether Ctrl+Z, with *control* focused, would undo a page arrangement."""
        page = getattr(self, "current", None)
        if (
            not getattr(self, "move_history", ()) and not getattr(page, "image_undo", None)
        ) or getattr(self, "busy", False):
            return False
        if not callable(getattr(self, "undo_page_move", None)):
            return False
        if control is None:
            return True
        return control is getattr(self, "editor", None) and not control.IsEditable()

    def page_list_has_focus(self):
        page_list = getattr(self, "page_list", None)
        return page_list is not None and wx.Window.FindFocus() is page_list

    def edit_text(self, key):
        """Run one Edit command on the focused text control, if it can do it now."""
        control = focused_text()
        if control is None or not text_states(control)[key]:
            return False
        ACTIONS[key](control)
        return True

    def watch_edit_menu(self):
        self.Bind(wx.EVT_MENU_OPEN, self.edit_menu_opened)
        self.Bind(wx.EVT_MENU_CLOSE, self.edit_menu_closed)

    def edit_menu_opened(self, event):
        for key, enabled in self.edit_states().items():
            self.commands[key].Enable(enabled)
        event.Skip()

    def edit_menu_closed(self, event):
        for key in EDIT_KEYS:
            self.commands[key].Enable(True)
        event.Skip()
