"""Native context commands for the Scan workspace and its status cells."""

from functools import partial

import wx

from quill.apps.scan_edit import can_redo, redo_text, undo_text
from quill.io.scanning.models import ocr_status
from quill.ui.dialog_contract import show_message_box
from quill.ui.native_status_bar import native_status_text
from quill.ui.workbench_status_bar import StatusCell, WorkbenchStatusBar

PAGE = (
    "check",
    "left",
    "right",
    "half",
    "undo",
    "reset",
    "retry",
    "review",
    "editor",
    "text",
    "image",
    "working",
    "share",
    "alt_text",
    "ask_page",
    "revise",
    "scribe_page",
)
SCANNER = ("details", "refresh", "default", "clear_default", "scan", "raw", "cancel")
CELLS = (
    ("Scanner", SCANNER),
    ("Acquisition", ("details", "scan", "raw", "cancel")),
    ("OCR", ("ocr", "retry", "review")),
    ("Activity", ("cancel", "status")),
    ("Page", PAGE),
    ("Document", ("session", "text", "scribe_file", "scribe_jobs")),
)


def copy_text(text):
    if wx.TheClipboard.Open():
        try:
            return wx.TheClipboard.SetData(wx.TextDataObject(text))
        finally:
            wx.TheClipboard.Close()
    return False


def unique_access_keys(labels):
    """Keep each row's first unclaimed access key; drop a repeat rather than duplicate it."""
    used, result = set(), []
    for label in labels:
        index = label.find("&")
        letter = label[index + 1].lower() if 0 <= index < len(label) - 1 else ""
        if letter and letter in used:
            label = label[:index] + label[index + 1 :]
        elif letter:
            used.add(letter)
        result.append(label)
    return result


def is_context_key(event):
    return (event.GetKeyCode() == wx.WXK_F10 and event.ShiftDown()) or (
        event.GetKeyCode() == wx.WXK_WINDOWS_MENU
    )


class ScanStatusBar(WorkbenchStatusBar):
    def _on_key(self, event, cell):
        if is_context_key(event):
            self.show_menu(cell)
        elif event.GetKeyCode() == wx.WXK_F1:
            self._show_help(cell)
        else:
            super()._on_key(event, cell)


class ScanContext:
    def copy_page_text(self):
        self.copy(self.frame.editor.GetValue())

    def __init__(self, frame, panel, layout):
        self.frame = frame
        self.values = [""] * len(CELLS)
        self.cells = ScanStatusBar(
            frame,
            panel,
            [
                StatusCell(
                    name,
                    name,
                    lambda i=i: self.values[i],
                    f"{name} status. Open its menu for available actions, copy or help.",
                    menu=lambda keys=keys: self.available(keys),
                )
                for i, (name, keys) in enumerate(CELLS)
            ],
            copy_text=self.copy,
            show_help=lambda cell: show_message_box(cell.help, cell.name, wx.OK, frame),
        )
        layout.Add(self.cells.panel, 0, wx.EXPAND)
        for control in (frame.scanners, frame.page_list, frame.editor, frame.GetStatusBar()):
            control.Bind(wx.EVT_CONTEXT_MENU, partial(self.context, control))
            control.Bind(wx.EVT_KEY_DOWN, partial(self.key, control))

    def copy(self, text):
        if not copy_text(text):
            self.frame.say("Clipboard unavailable.")

    def focus_status(self):
        if self.cells.has_focus():
            self.cells.leave()
        else:
            self.cells.enter(wx.Window.FindFocus())

    def refresh(self):
        f = self.frame
        language = "English" if f.ocr.language == "eng" else f.ocr.language
        self.values = [
            f.scanners.GetStringSelection() or "No scanner selected",
            "Flatbed, 300 DPI grayscale",
            ocr_status(f.ocr.engine, language),
            f.state,
            f"Page {f.page_list.GetSelection() + 1} of {len(f.pages)}",
            "Unsaved work" if f.unsaved else "Ready",
        ]
        f.status = native_status_text(self.values)
        self.cells.refresh()

    def details(self):
        f = self.frame
        index = f.scanners.GetSelection()
        if 0 <= index < len(f.devices):
            name, device, source = f.devices[index]
            text = f"{name}\nDevice: {device}\nSource: {source}\nAvailable at the last refresh."
        else:
            text = "No scanner selected. Refresh scanners or choose a listed flatbed."
        show_message_box(text, "Scanner details", wx.OK, f)

    def clear_default(self):
        f = self.frame
        try:
            f.settings_path.unlink(missing_ok=True)
        except OSError:
            f.say("Could not clear the default scanner. Check settings folder permissions.")
            return
        f.preferred = None
        f.say("Default scanner cleared.")

    def command_rows(self, keys):
        f = self.frame
        return [
            (
                f.commands[k].GetItemLabel(),
                f.commands[k].IsEnabled(),
                partial(self.run_command, k),
            )
            for k in keys
            if k in f.commands
        ]

    def run_command(self, key):
        item = self.frame.commands[key]
        if item.IsEnabled():
            self.frame.ProcessCommand(item.GetId())

    def available(self, keys):
        rows = [(label, action) for label, enabled, action in self.command_rows(keys) if enabled]
        labels = unique_access_keys([label for label, _action in rows])
        return [(label, action) for label, (_label, action) in zip(labels, rows, strict=True)]

    def editor_rows(self):
        e = self.frame.editor
        return [
            ("&Undo", e.CanUndo(), lambda: undo_text(e)),
            ("&Redo", can_redo(e), lambda: redo_text(e)),
            ("Cu&t", e.CanCut(), e.Cut),
            ("&Copy", e.CanCopy(), e.Copy),
            ("&Paste", e.IsEditable() and e.CanPaste(), e.Paste),
            ("Select &all", bool(e.GetLastPosition()), e.SelectAll),
            *self.command_rows(("copy_text", "text", "review")),
        ]

    def key(self, control, event):
        if is_context_key(event):
            self.popup(control, wx.DefaultPosition)
        else:
            event.Skip()

    def context(self, control, event):
        pos = event.GetPosition()
        self.popup(
            control,
            wx.DefaultPosition if pos == wx.DefaultPosition else control.ScreenToClient(pos),
        )

    def popup(self, control, pos):
        f = self.frame

        def selected_source():
            index = f.scanners.GetSelection()
            return f.devices[index][1:] if 0 <= index < len(f.devices) else None

        page, device = f.current, selected_source()
        if control is f.scanners:
            rows = self.command_rows(SCANNER)
        elif control is f.page_list:
            rows = self.command_rows(PAGE)
        elif control is f.editor:
            rows = self.editor_rows()
        else:
            rows = self.command_rows(("focus_status", "status", "copy_status"))
        menu = wx.Menu()
        try:
            actions = {}
            labels = unique_access_keys([label for label, _enabled, _action in rows])
            for label, (_label, enabled, action) in zip(labels, rows, strict=True):
                item = menu.Append(wx.ID_ANY, label)
                item.Enable(enabled)
                actions[item.GetId()] = action
            choice = control.GetPopupMenuSelectionFromUser(menu, pos)
        finally:
            menu.Destroy()
        if choice in actions and f.current is page and device == selected_source():
            actions[choice]()
        elif wx.Window.FindFocus() is not control:
            # Escape or a dismissed menu returns to the control it was opened from.
            control.SetFocus()
