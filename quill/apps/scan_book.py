"""Local named flatbed presets, page-turn capture and document Find."""

import json
import re
from dataclasses import asdict
from weakref import ref

import wx

from quill.core.atomic_io import atomic_output
from quill.ui.dialog_contract import show_modal_dialog
from quill.ui.text_positions import control_position

PRESETS = ("Read", "Archive", "Book")
RESULT_LIMIT = 100
TEXT_LIMIT = 8_000_000


def document_matches(pages, query):
    """Return literal case-insensitive matches in editor text and a truncation flag."""
    results = []
    remaining = TEXT_LIMIT
    if not query or len(query) > 256:
        raise ValueError("Enter between 1 and 256 characters.")
    pattern = re.compile(re.escape(query), re.IGNORECASE)
    for number, page in enumerate(pages):
        text = page.corrected
        end = min(remaining, len(text))
        for match in pattern.finditer(text, 0, end):
            if len(results) == RESULT_LIMIT:
                return results, True
            start, stop = match.span()
            excerpt = " ".join(text[max(0, start - 25) : stop + 25].split())
            results.append((number, start, stop, f"Page {number + 1}. {excerpt}"))
        if end < len(text):
            return results, True
        remaining -= end
    return results, False


def editor_offset(editor, text, index):
    """wxMSW multiline text positions count CRLFs and UTF-16 code units."""
    return control_position(editor, text, index)


class BookCommands:
    find_origin = None

    def book_states(self, selected):
        """Enabled state of the book capture, preset and Find commands."""
        return {
            "book": not self.busy,
            "preset_run": not self.busy,
            "preset_save": selected and not self.busy,
            "find_back": self.find_origin is not None and not self.busy,
            "find_pages": True,  # the handler says why it cannot search
        }

    def book_commands(self):
        return [
            ("preset_save", "Save current scanner as preset...", self.save_capture_preset),
            ("preset_run", "Scan with saved preset...", self.choose_capture_preset),
            # Ctrl+Shift+F5, beside F5 Scan and Shift+F5, not F8: F8 starts a
            # selection everywhere else in the family, and a QUILL habit pressed
            # in the page text should never start the scanner (rules 2 and 4).
            # QUILL's Ctrl+Shift+F5 is only an alias of List Bookmarks, which
            # Scan does not have; Studio keeps its own Describe a Folder there.
            (
                "book",
                "Scan next book page\tCtrl+Shift+F5",
                lambda: self.run_capture_preset("Book"),
            ),
        ]

    def choose_preset_name(self, title):
        with wx.SingleChoiceDialog(
            self, "Read and Book use local OCR. Archive keeps the image.", title, PRESETS
        ) as dialog:
            if show_modal_dialog(dialog, title) == wx.ID_OK:
                return PRESETS[dialog.GetSelection()]
        return None

    def preset_path(self, name):
        return self.settings_path.with_name(f"preset-{name.lower()}.json")

    def save_capture_preset(self):
        index = self.scanners.GetSelection()
        if self.busy or not 0 <= index < len(self.devices):
            return
        name = self.choose_preset_name("Save current scanner as preset")
        if not name:
            return
        device, source = self.devices[index][1:]
        data = {
            "device": device,
            "source": source,
            "dpi": 300,
            "color": "gray",
            "ocr": asdict(self.ocr),
        }
        try:
            with atomic_output(self.preset_path(name)) as dest:
                dest.write_text(json.dumps(data), encoding="utf-8")
        except OSError:
            self.say("Could not save preset. Check settings folder permissions.")
            return
        self.say(f"{name} preset saved for {self.devices[index][0]}, 300 DPI grayscale.")

    def choose_capture_preset(self):
        name = self.choose_preset_name("Scan with saved preset")
        if name:
            self.run_capture_preset(name)

    def run_capture_preset(self, name):
        if self.busy:
            return
        try:
            data = json.loads(self.preset_path(name).read_text(encoding="utf-8"))
            if not isinstance(data, dict) or data["dpi"] != 300 or data["color"] != "gray":
                raise ValueError
            source = (data["device"], data["source"])
            ocr = data["ocr"]
        except (OSError, ValueError, KeyError):
            self.say(f"Choose a scanner and save the {name} preset first.")
            return
        index = next((i for i, item in enumerate(self.devices) if item[1:] == source), None)
        if index is None:
            self.say(f"{name} scanner unavailable. Refresh or explicitly save a new preset.")
            return
        if name != "Archive" and ocr != asdict(self.ocr):
            self.say(
                f"Reading models and settings differ from {name}. "
                "Restore them or save the preset again."
            )
            return
        self.scanners.SetSelection(index)
        self.scan(name != "Archive", book=name == "Book")

    def find_blocked(self):
        """Say why a search cannot run now; False when it can."""
        reason = (
            "Wait for the current operation to finish."
            if self.busy
            else ("" if self.pages else "No pages to search. Scan or open a page first.")
        )
        if reason:
            self.say(reason)
        return bool(reason)

    def find_in_pages(self):
        if self.find_blocked():
            return
        with wx.TextEntryDialog(
            self,
            "Find literal text across page editors (up to 256 characters).",
            "Find in all pages",
        ) as dialog:
            if show_modal_dialog(dialog, "Find in all pages") != wx.ID_OK:
                return
            query = dialog.GetValue()
        try:
            matches, capped = document_matches(self.pages, query)
        except ValueError as error:
            self.say(str(error))
            return
        self.find_query = query
        if not matches:
            self.say(
                "No matches in the searched text." + (" Search limit reached." if capped else "")
            )
            return
        prompt = "Select a match to read in its editor."
        if capped:
            prompt += " Search limit reached. Narrow the search."
        with wx.SingleChoiceDialog(
            self, prompt, "Document matches", [m[3] for m in matches]
        ) as dialog:
            if show_modal_dialog(dialog, "Document matches") != wx.ID_OK:
                return
            number, start, stop, _ = matches[dialog.GetSelection()]
        self.find_origin = (ref(self.current), self.editor.GetSelection())
        self.select_page(number)
        text = self.current.corrected
        first, last = (editor_offset(self.editor, text, i) for i in (start, stop))
        self.editor.SetSelection(first, last)
        self.editor.ShowPosition(first)
        self.editor.SetFocus()

    def return_from_match(self):
        if self.find_origin is None:
            return
        page_ref, selection = self.find_origin
        self.find_origin = None
        page = page_ref()
        for index, current in enumerate(self.pages):
            if page is current:
                self.select_page(index)
                self.editor.SetSelection(*selection)
                self.editor.SetFocus()
                return
        self.say("The original search page is no longer open.")
