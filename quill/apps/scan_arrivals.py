"""New ways in and around (qs.md stage 8): paste or drop a picture, a phone folder,
Page information, page labels, and F6 between the window's areas.

Every way in ends in ``add_pictures`` (scan_inbox), so a pasted screenshot, a
dropped PDF and a photo that lands in the phone folder are read exactly like an
imported picture. The phone folder is Route A of qs.md Part 7: point Scan at the
folder an iPhone or Android phone already syncs its camera roll or document
scans to (iCloud Photos, OneDrive), and new pictures there become pages.
"""

import json
import logging
from pathlib import Path
from uuid import uuid4

import wx

from quill.apps.scan_ocr_compare import copy_text
from quill.core.atomic_io import atomic_output
from quill.io.scanning import scan_paths
from quill.io.scanning.inbox import (
    KES_SUFFIX,
    PDF_SUFFIX,
    PICTURE_SUFFIXES,
)
from quill.io.scanning.models import engine_label
from quill.ui.dialog_contract import (
    apply_modal_ids,
    bind_close_button,
    show_message_box,
    show_modal_dialog,
)
from quill.ui.dpi import dip_size

_log = logging.getLogger(__name__)

#: How often the phone folder is looked at, in milliseconds.
PHONE_EVERY = 15_000

#: What a page row can say, in the words the Page labels window uses.
LABEL_ITEMS = {
    "status": "Status",
    "confidence": "Confidence",
    "check": "Lines to check",
    "summary": "Summary",
    "first": "First line",
}
DEFAULT_LABELS = ("status",)


def page_row(page, number, items):
    """The page list's row for *page*: "Page 3, read, 92 percent, Bill from ..."."""
    parts = [page.label(number)]
    reading = page.reading
    for item in items:
        if item == "status":
            if page.text_image_stale:
                parts.append("text from previous image; read again")
            elif page.problem:
                parts.append("failed")
            elif page.attempted:
                parts.append("read" if page.corrected.strip() else "no text")
            else:
                parts.append("not read")
        elif item == "confidence" and reading is not None and reading.average_confidence:
            parts.append(f"{round(reading.average_confidence)} percent")
        elif item == "check" and reading is not None and reading.low_confidence_count:
            count = reading.low_confidence_count
            parts.append(f"{count} line{'s' if count != 1 else ''} to check")
        elif item == "summary" and page.summary:
            parts.append(page.summary.rstrip("."))
        elif item == "first":
            first = next((line.strip() for line in page.corrected.splitlines() if line.strip()), "")
            if first:
                parts.append(first[:60])
    return ", ".join(parts)


def page_information(page, number):
    """Everything Scan knows about one page, one fact to a line."""
    rows = [f"Page {number}"]
    try:
        from PIL import Image

        with Image.open(page.working_source) as image:
            rows.append(f"Picture: {image.width} by {image.height} pixels, {image.format}")
            dpi = image.info.get("dpi")
            if dpi:
                rows.append(f"Resolution: {round(float(dpi[0]))} dots per inch")
    except (OSError, ValueError):
        rows.append("Picture: could not be opened")
    if page.replacement is not None:
        rows.append("Working picture changed; the original image is kept")
    rows.append(f"Turned: {page.turns * 90} degrees from the original")
    if page.side:
        rows.append(f"Marked sensitive: {page.side}")
    if page.text_image_stale:
        rows.append("Text is from a previous working image; read this page again")
    if page.reading is not None:
        reading = page.reading
        rows.append(f"Read by: {engine_label(reading.model_id)}")
        if reading.average_confidence is not None:
            rows.append(f"Average confidence: {round(reading.average_confidence)} percent")
        rows.append(f"Lines to check: {reading.low_confidence_count}")
        if reading.elapsed_ms:
            rows.append(f"Reading took: {reading.elapsed_ms / 1000:.1f} seconds")
    elif page.problem:
        rows.append(f"Reading failed: {page.problem}")
    elif not page.attempted:
        rows.append("Not read yet")
    words = len(page.corrected.split())
    rows.append(f"Text: {words} word{'s' if words != 1 else ''}")
    if page.edited:
        rows.append("You have corrected the text")
    if page.summary:
        rows.append(f"Summary: {page.summary}")
    if page.description:
        rows.append(f"Description: {page.description}")
    if page.import_evidence:
        rows.append(f"When added: {page.import_evidence}")
    rows.extend(f"Note: {note}" for note in page.notes)
    return "\n".join(rows)


class _Drop(wx.FileDropTarget):
    def __init__(self, window):
        super().__init__()
        self.window = window

    def OnDropFiles(self, _x, _y, filenames):  # noqa: N802 - wx's name
        wx.CallAfter(self.window.add_pictures, [Path(name) for name in filenames], "by drop")
        return True


class PageLabelsDialog(wx.Dialog):
    """Choose what each page row says, and in what order. No check boxes: a
    list in reading order, with Add, Move Up, Move Down and Remove."""

    def __init__(self, parent, chosen):
        super().__init__(parent, title="Page labels")
        self.chosen = [item for item in chosen if item in LABEL_ITEMS]
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="Each page row says its number, then:"), 0, wx.ALL, 8)
        root.Add(wx.StaticText(self, label="&Items, in order:"), 0, wx.LEFT | wx.RIGHT, 8)
        self.items = wx.ListBox(self, size=dip_size(self, 320, 140))
        self.items.SetHelpText(
            "What each row of the page list says after the page number, in the order a "
            "screen reader reads it. Move Up and Move Down change the order."
        )
        root.Add(self.items, 1, wx.EXPAND | wx.ALL, 8)
        add_row = wx.BoxSizer(wx.HORIZONTAL)
        add_row.Add(wx.StaticText(self, label="Add an i&tem:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.spare = wx.Choice(self)
        self.spare.SetHelpText("An item the rows do not say yet. Choose Add to add it.")
        add_row.Add(self.spare, 1, wx.LEFT, 6)
        add = wx.Button(self, label="&Add")
        add.SetHelpText("Add the chosen item to the end of the list.")
        add_row.Add(add, 0, wx.LEFT, 6)
        root.Add(add_row, 0, wx.EXPAND | wx.ALL, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        up = wx.Button(self, label="Move &Up")
        up.SetHelpText("Say the selected item earlier.")
        down = wx.Button(self, label="Move &Down")
        down.SetHelpText("Say the selected item later.")
        remove = wx.Button(self, label="&Remove")
        remove.SetHelpText("Stop saying the selected item.")
        ok = wx.Button(self, wx.ID_OK, "OK")
        ok.SetHelpText("Use these labels for every page row.")
        cancel = wx.Button(self, wx.ID_CANCEL, "Cancel")
        cancel.SetHelpText("Keep the labels as they were.")
        for button in (up, down, remove, ok, cancel):
            buttons.Add(button, 0, wx.RIGHT, 6)
        root.Add(buttons, 0, wx.ALL, 8)
        add.Bind(wx.EVT_BUTTON, self.on_add)
        up.Bind(wx.EVT_BUTTON, lambda _e: self.move(-1))
        down.Bind(wx.EVT_BUTTON, lambda _e: self.move(1))
        remove.Bind(wx.EVT_BUTTON, self.on_remove)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        bind_close_button(self, cancel, modeless=False)
        self.SetSizerAndFit(root)
        self.show(0)
        self.items.SetFocus()

    def show(self, select):
        self.items.Set([LABEL_ITEMS[item] for item in self.chosen])
        if self.chosen:
            self.items.SetSelection(max(0, min(select, len(self.chosen) - 1)))
        self.left = [key for key in LABEL_ITEMS if key not in self.chosen]
        self.spare.Set([LABEL_ITEMS[key] for key in self.left])
        if self.left:
            self.spare.SetSelection(0)

    def on_add(self, _event):
        index = self.spare.GetSelection()
        if 0 <= index < len(self.left):
            self.chosen.append(self.left[index])
            self.show(len(self.chosen) - 1)

    def on_remove(self, _event):
        index = self.items.GetSelection()
        if 0 <= index < len(self.chosen):
            del self.chosen[index]
            self.show(index)

    def move(self, step):
        index = self.items.GetSelection()
        target = index + step
        if 0 <= index < len(self.chosen) and 0 <= target < len(self.chosen):
            self.chosen[index], self.chosen[target] = self.chosen[target], self.chosen[index]
            self.show(target)


class PageInformationDialog(wx.Dialog):
    def __init__(self, parent, text, number, title=""):
        super().__init__(
            parent,
            title=title or f"Page {number} information",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.text = text
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Details:"), 0, wx.LEFT | wx.TOP, 8)
        self.body = wx.TextCtrl(
            self, value=text, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self, 520, 300)
        )
        self.body.SetHelpText("Everything Scan knows about this page, one fact to a line.")
        root.Add(self.body, 1, wx.EXPAND | wx.ALL, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        copy = wx.Button(self, label="C&opy All")
        copy.SetHelpText("Put all of this on the clipboard.")
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        close.SetHelpText("Close this window.")
        row.Add(copy, 0, wx.RIGHT, 6)
        row.Add(close, 0)
        root.Add(row, 0, wx.ALL, 8)
        copy.Bind(wx.EVT_BUTTON, self.on_copy)
        apply_modal_ids(self, affirmative_id=wx.ID_CANCEL, cancel_id=wx.ID_CANCEL)
        bind_close_button(self, close, modeless=False)
        self.SetSizerAndFit(root)
        self.body.SetFocus()

    def on_copy(self, _event):
        parent = self.GetParent()
        parent.say("Page information copied." if copy_text(self.text) else "Clipboard unavailable.")


class ScanArrivals:
    def arrivals_commands(self):
        return [
            ("paste_picture", "&Paste a picture as a page\tCtrl+Shift+V", self.paste_picture),
            ("phone_folder", "&Phone folder...", self.choose_phone_folder),
            ("page_info", "Page &information...\tAlt+Enter", self.show_page_information),
            ("page_labels", "Page &labels...", self.choose_page_labels),
            ("next_area", "&Next area\tF6", lambda: self.move_area(1)),
            ("previous_area", "&Previous area\tShift+F6", lambda: self.move_area(-1)),
        ]

    def start_arrivals(self):
        """Accept dropped files, and start looking at the phone folder."""
        for target in (self, self.page_list):
            target.SetDropTarget(_Drop(self))
        self.phone_timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, lambda _e: self.check_phone_folder(), self.phone_timer)
        if self.phone_settings().get("folder"):
            self.phone_timer.Start(PHONE_EVERY)

    # -- paste ----------------------------------------------------------------

    def paste_picture(self):
        """A picture or picture files on the clipboard become pages."""
        bitmap, files = None, []
        clipboard = wx.TheClipboard
        if not clipboard.Open():
            self.say("Clipboard unavailable.")
            return
        try:
            if clipboard.IsSupported(wx.DataFormat(wx.DF_FILENAME)):
                data = wx.FileDataObject()
                if clipboard.GetData(data):
                    files = [Path(name) for name in data.GetFilenames()]
            elif clipboard.IsSupported(wx.DataFormat(wx.DF_BITMAP)):
                data = wx.BitmapDataObject()
                if clipboard.GetData(data):
                    bitmap = data.GetBitmap()
        finally:
            clipboard.Close()
        if files:
            self.add_pictures(files, "from the clipboard")
            return
        if bitmap is None or not bitmap.IsOk():
            self.say("There is no picture on the clipboard. Copy a picture or a screenshot first.")
            return
        target = Path(self.storage.name) / f"pasted-{uuid4().hex}.png"
        if not bitmap.SaveFile(str(target), wx.BITMAP_TYPE_PNG):
            self.say("Could not keep the pasted picture. Check available disk space.")
            return
        self.add_pictures([target], "from the clipboard")

    def clipboard_has_picture(self):
        clipboard = wx.TheClipboard
        if not clipboard.Open():
            return False
        try:
            return clipboard.IsSupported(wx.DataFormat(wx.DF_BITMAP)) or clipboard.IsSupported(
                wx.DataFormat(wx.DF_FILENAME)
            )
        finally:
            clipboard.Close()

    # -- phone folder -----------------------------------------------------------

    def phone_path(self):
        return scan_paths.machine_file(self.settings_path, "phone.json")

    def phone_settings(self):
        try:
            data = json.loads(self.phone_path().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def save_phone_settings(self, data):
        try:
            with atomic_output(self.phone_path()) as temp:
                temp.write_text(json.dumps(data, indent=1), encoding="utf-8")
        except OSError:
            _log.warning("Could not save the phone folder settings.", exc_info=True)
            self.say("Could not save the phone folder settings. Check the settings folder.")
            return False
        return True

    def choose_phone_folder(self):
        current = self.phone_settings().get("folder", "")
        if current:
            answer = show_message_box(
                f"Scan is watching {current}. Choose a different folder? No stops watching it.",
                "Phone folder",
                wx.YES_NO | wx.CANCEL,
                self,
            )
            if answer == wx.CANCEL:
                return
            if answer == wx.NO:
                if not self.save_phone_settings({}):
                    return
                self.phone_timer.Stop()
                self.say("Scan has stopped watching the phone folder.")
                return
        with wx.DirDialog(
            self, "Choose the folder your phone saves pictures to", defaultPath=current
        ) as dialog:
            if show_modal_dialog(dialog, "Phone folder") != wx.ID_OK:
                return
            folder = Path(dialog.GetPath())
        try:
            pictures = self.phone_pictures(folder)
            signatures = {path.name: self.phone_signature(path) for path in pictures}
        except OSError as error:
            self.say(f"Cannot read the phone folder: {error}")
            return
        seen = sorted(signatures)
        if not self.save_phone_settings({
            "folder": str(folder),
            "seen": seen,
            "signatures": signatures,
            "signature_version": 1,
        }):
            return
        self._phone_observed = {}
        self._phone_blocked_memory = set()
        self.phone_timer.Start(PHONE_EVERY)
        self.say(
            f"Watching {folder.name}. New pictures there become pages; "
            f"the {len(seen)} already there are left alone."
        )

    def phone_pictures(self, folder):
        accepted_phone = (*PICTURE_SUFFIXES, PDF_SUFFIX, KES_SUFFIX)
        return [
            path
            for path in folder.iterdir()
            if path.is_file() and path.suffix.casefold() in accepted_phone
        ]

    @staticmethod
    def phone_signature(path):
        state = path.stat()
        return [state.st_size, state.st_mtime_ns, state.st_ctime_ns]

    def check_phone_folder(self):
        if self.busy or getattr(self, "closed", False) or getattr(self, "_phone_inflight", False):
            return
        settings = self.phone_settings()
        folder = Path(settings.get("folder", "")) if settings.get("folder") else None
        if folder is None:
            return
        try:
            pictures = self.phone_pictures(folder)
            signatures = {path.name: self.phone_signature(path) for path in pictures}
        except OSError as error:
            if not getattr(self, "_phone_folder_unavailable", False):
                _log.warning("Could not read the phone folder.", exc_info=True)
                self.say(f"Phone folder unavailable: {error}")
                self._phone_folder_unavailable = True
            return
        self._phone_folder_unavailable = False
        seen = set(settings.get("seen", []))
        recorded = settings.get("signatures", {})
        if not isinstance(recorded, dict):
            recorded = {}
        if settings.get("signature_version") != 1:
            recorded = {name: signatures[name] for name in seen if name in signatures}
            settings["signatures"], settings["signature_version"] = recorded, 1
            if not self.save_phone_settings(settings):
                return
        blocked = settings.get("blocked", {})
        if not isinstance(blocked, dict):
            blocked = {}
        observed = getattr(self, "_phone_observed", {})
        memory_blocked = getattr(self, "_phone_blocked_memory", set())
        self._phone_observed = observed
        self._phone_blocked_memory = memory_blocked
        for path in sorted(pictures, key=lambda p: (signatures[p.name][1], p.name)):
            signature = signatures[path.name]
            key = (str(folder), path.name)
            if (
                signature[0] <= 0
                or recorded.get(path.name) == signature
                or path.name in blocked
                or key in memory_blocked
            ):
                continue
            previous = observed.get(key)
            observed[key] = signature
            if previous != signature:
                continue
            self._phone_inflight = True

            def completed(success, *, selected=path, version=signature):
                self._phone_inflight = False
                current = self.phone_settings()
                if current.get("folder") != str(folder):
                    return
                if success:
                    saved = current.get("signatures", {})
                    if not isinstance(saved, dict):
                        saved = {}
                    saved[selected.name] = version
                    current["signatures"] = saved
                    current["signature_version"] = 1
                    current["seen"] = sorted(set(current.get("seen", [])) | {selected.name})
                else:
                    failed = current.get("blocked", {})
                    if not isinstance(failed, dict):
                        failed = {}
                    failed[selected.name] = version
                    current["blocked"] = failed
                    self.say(
                        f"Import of {selected.name} did not finish. Review any retained pages, "
                        "then use Batch, Add files to retry. Reset the phone folder to watch "
                        "that filename again."
                    )
                if not self.save_phone_settings(current):
                    memory_blocked.add((str(folder), selected.name))
                    self.say(
                        "Phone folder status was not saved. Review this file before retrying "
                        "or restarting Scan; the original is unchanged."
                    )

            if not self.add_pictures([path], "from your phone folder", completed=completed):
                self._phone_inflight = False
            return

    # -- page information and labels ----------------------------------------------

    def show_page_information(self):
        page = self.current
        if page is None:
            self.say("There is no page yet. Press F5 to scan one.")
            return
        number = self.pages.index(page) + 1
        dialog = PageInformationDialog(self, page_information(page, number), number)
        try:
            show_modal_dialog(dialog, "Page information")
        finally:
            dialog.Destroy()

    def labels_path(self):
        return self.settings_path.with_name("page_labels.json")

    def page_label_items(self):
        if not hasattr(self, "_label_items"):
            try:
                raw = json.loads(self.labels_path().read_text(encoding="utf-8"))
            except (OSError, ValueError):
                raw = list(DEFAULT_LABELS)
            items = raw if isinstance(raw, list) else list(DEFAULT_LABELS)
            self._label_items = tuple(i for i in items if i in LABEL_ITEMS)
        return self._label_items

    def choose_page_labels(self):
        dialog = PageLabelsDialog(self, self.page_label_items())
        try:
            if show_modal_dialog(dialog, "Page labels") != wx.ID_OK:
                return
            chosen = tuple(dialog.chosen)
        finally:
            dialog.Destroy()
        self._label_items = chosen
        try:
            with atomic_output(self.labels_path()) as temp:
                temp.write_text(json.dumps(list(chosen)), encoding="utf-8")
        except OSError:
            self.say("Could not save the page labels. Check folder permissions.")
            return
        self.refresh_page_rows()
        self.say("Page labels saved.")

    def refresh_page_rows(self):
        """Rewrite only the rows whose words changed."""
        items = self.page_label_items()
        for index, page in enumerate(self.pages):
            if index >= self.page_list.GetCount():
                break
            row = page_row(page, index + 1, items)
            if self.page_list.GetString(index) != row:
                self.page_list.SetString(index, row)

    # -- F6 -------------------------------------------------------------------------

    def move_area(self, step):
        """F6 and Shift+F6: Get pages from, scanners, pages, text, status, and round again."""
        cells = self.context.cells
        source = getattr(self, "source", None)
        areas = [self.scanners, self.page_list, self.editor, "status"]
        if source is not None:
            areas.insert(0, source.area())
        last = len(areas) - 1
        if cells.has_focus():
            here = last
        else:
            focus = wx.Window.FindFocus()
            if source is not None and source.holds(focus):
                focus = areas[0]
            here = next((i for i, area in enumerate(areas[:last]) if area is focus), -1)
        for offset in range(1, len(areas) + 1):
            target = areas[(here + step * offset) % len(areas)]
            if target == "status":
                if cells.enter(self.editor):
                    return
                continue
            if cells.has_focus():
                cells.leave()
            if target.IsShownOnScreen() and target.IsEnabled():
                target.SetFocus()
                return
