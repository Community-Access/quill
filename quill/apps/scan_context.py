"""Native context commands for the Scan workspace and its status cells."""

from functools import partial

import wx

from quill.apps.scan_edit import can_redo, redo_text, undo_text
from quill.apps.scan_flatbeds import interface_words
from quill.io.scanning import scan_paths
from quill.io.scanning.models import model as model_spec
from quill.io.scanning.models import ocr_status
from quill.io.scanning.recognition import available_engines
from quill.ui.dialog_contract import show_message_box
from quill.ui.native_status_bar import ai_status_value, native_status_text
from quill.ui.workbench_status_bar import StatusCell, WorkbenchStatusBar

PAGE = (
    "check",
    "left",
    "right",
    "half",
    "flip_horizontal",
    "flip_vertical",
    "undo_image",
    "revert_image",
    "retry",
    "rescan_page",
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


#: What the Scanner and Acquisition cells say for each Get pages from choice
#: other than the flatbed, whose cells name the scanner and how it scans.
SOURCE_CELLS = {
    "camera": ("Camera", "Camera picture"),
    "phone": ("Phone over Wi-Fi", "Pictures sent from your phone"),
    "files": ("Pictures or PDFs on this computer", "Pictures or PDFs you choose"),
}
#: How the flatbed scans (``quill.io.scanning.start_flatbed``).
FLATBED_SCAN = "Flatbed, 300 DPI grayscale"


def source_cells(choice, scanner):
    """(Scanner cell, Acquisition cell) for the chosen source and selected scanner."""
    if choice in SOURCE_CELLS:
        return SOURCE_CELLS[choice]
    return (scanner or "No scanner selected", FLATBED_SCAN)


def page_cell(pages, current):
    """The Page cell: "Page 2 of 5", or "No pages"."""
    if not pages:
        return "No pages"
    number = next((i for i, page in enumerate(pages, 1) if page is current), 0)
    return f"Page {number} of {len(pages)}" if number else f"{len(pages)} pages, none selected"


def percent_box(rect):
    """A (left, top, width, height) box in percent, as a sentence, never a tuple."""
    left, top, width, height = rect
    return f"left {left}, top {top}, width {width} and height {height} percent"


def ai_cell(frame):
    """Last cell uses the same provider selection as the rest of the family."""
    return StatusCell(
        "AI",
        "AI",
        lambda: ai_status_value(frame) or "Status unavailable",
        "Which AI is in use. Press Enter to open Choose Your AI.",
        activate=frame.cmd_ai_choose,
        menu=lambda: [("Choose Your AI...", frame.cmd_ai_choose)],
    )


class ScanContext:
    def copy_page_text(self):
        # The page's own text, never the text box's words while there is no page.
        page = self.frame.current
        if page is None:
            self.frame.say("There is no page yet. Press F5 to scan one.")
            return
        self.copy(page.corrected)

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
            ]
            + [ai_cell(frame)],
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
        source = getattr(f, "source", None)
        choice = getattr(source, "choice", "flatbed")
        self.values = [
            *source_cells(choice, f.scanners.GetStringSelection()),
            ocr_status(f.ocr.engine, language),
            f.state,
            page_cell(f.pages, f.current),
            "Unsaved work" if f.unsaved else "Ready",
        ]
        ai = ai_status_value(f)
        f.status = native_status_text([*self.values, f"AI: {ai or 'Status unavailable'}"])
        self.cells.refresh()

    def details(self):
        f = self.frame
        index = f.scanners.GetSelection()
        if 0 <= index < len(f.devices):
            name, device, source = f.devices[index]
            text = (
                f"{name}\nInterface: {interface_words(device, source)}\nDevice: {device}\n"
                f"Source: {source}\nAvailable at the last refresh."
            )
        else:
            text = "No scanner selected. Refresh scanners or choose a listed flatbed."
        show_message_box(text, "Scanner details", wx.OK, f)

    def clear_default(self):
        f = self.frame
        try:
            scan_paths.scanner_file(f).unlink(missing_ok=True)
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
                f.command_allowed(k) and f.commands[k].IsEnabled(),
                partial(self.run_command, k),
            )
            for k in keys
            if k in f.commands
        ]

    def run_command(self, key):
        self.frame.ProcessCommand(self.frame.commands[key].GetId())

    def available(self, keys):
        rows = [(label, action) for label, enabled, action in self.command_rows(keys) if enabled]
        labels = unique_access_keys([label for label, _action in rows])
        return [(label, action) for label, (_label, action) in zip(labels, rows, strict=True)]

    def editor_rows(self):
        e = self.frame.editor
        # A misspelled word's corrections come first, as in both editors (wv.md).
        spelling = getattr(self.frame, "spelling_context_rows", None)
        return [
            *(spelling() if spelling is not None else []),
            ("&Undo", e.CanUndo(), lambda: undo_text(e)),
            ("&Redo", can_redo(e), lambda: redo_text(e)),
            ("Cu&t", e.CanCut(), e.Cut),
            ("&Copy", e.CanCopy(), e.Copy),
            ("&Paste", e.IsEditable() and e.CanPaste(), e.Paste),
            ("Select &all", bool(e.GetLastPosition()), e.SelectAll),
            *self.command_rows(("copy_text", "text", "review")),
        ]

    def after_retry(self, rows):
        """Where Read this page again with goes: just after Read this page again."""
        retry = self.frame.commands.get("retry")
        label = retry.GetItemLabel() if retry is not None else None
        return next((i + 1 for i, row in enumerate(rows) if row[0] == label), len(rows))

    def read_with_row(self):
        """Read this page again with > one row per reading model ready on this computer.

        Picking one reads the current page once with that model, the same as Read
        this page again (the new reading waits for review), without changing the
        model chosen for every page. The model in use says so.
        """
        f = self.frame
        try:
            ready = available_engines(f.ocr)
        except Exception:  # noqa: BLE001 - a menu shows what it could find
            ready = ()
        models = []
        for model_id in ready:
            spec = model_spec(model_id)
            name = (
                f"{spec.plain_name} ({spec.name})"
                if spec and spec.plain_name
                else (spec.name if spec else model_id)
            )
            if model_id == f.ocr.engine:
                name += ", in use"
            models.append((name, partial(self.read_with, model_id)))
        enabled = bool(models) and f.current is not None and not f.busy
        return ("Read this page again &with", enabled, models)

    def read_with(self, model_id):
        f = self.frame
        if f.current is None or f.busy:
            return
        f.recognize_page(f.current, retry=True, model=model_id)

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
        if control in (f.page_list, f.editor):
            rows.insert(self.after_retry(rows), self.read_with_row())
        menu = wx.Menu()
        try:
            actions = {}
            labels = unique_access_keys([label for label, _enabled, _action in rows])
            for label, (_label, enabled, action) in zip(labels, rows, strict=True):
                if isinstance(action, list):
                    sub = wx.Menu()
                    for name, run in action:
                        actions[sub.Append(wx.ID_ANY, name).GetId()] = run
                    menu.AppendSubMenu(sub, label).Enable(enabled)
                    continue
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
