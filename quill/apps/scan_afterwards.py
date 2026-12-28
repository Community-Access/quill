"""After a scan: a suggested name and folder, and Open in QUILL (qs.md Part 5, items 9, 10).

The name comes from the first page's summary ("2026-12-07 Consumers Energy
bill"), or, for File > Save page text and the page's image, from that page's
own summary and number ("2026-12-07 Consumers Energy bill page 7"); the
folder is the one last used for that kind of document, kept in
``folders.json`` beside Scan's other settings. Both are only suggestions: the
Save dialog still opens and anything can be changed there.

Open in QUILL puts the text of every page into the QUILL editor. Scan first
finds out what is installed, with the same check Scribe uses (QUILL, then QUILL
Lite), and the menu says which. When neither is installed the command still
works: the text opens in the default text editor, and Scan says where QUILL can
be had.
"""

import json
import logging
import os
from datetime import date
from pathlib import Path

import wx

from quill.core.atomic_io import atomic_copy, atomic_output
from quill.io.scanning import scan_paths
from quill.io.scanning.summary import Summary, suggested_name, summarize
from quill.ui.dialog_contract import show_modal_dialog

_log = logging.getLogger(__name__)

#: Where a family app that is not installed can be had.
GET_QUILL = "QUILL is free from the QuillVille downloads page."


def editor_installed():
    """ "QUILL", "QUILL Lite" or "" (the check Scribe's Open in editor uses)."""
    try:
        from quill.ui.scribe_app_host import editor_name

        return editor_name()
    except Exception:  # noqa: BLE001 - an unanswerable check means "not found"
        _log.exception("Could not check which editor is installed.")
        return ""


def open_label(editor):
    return f"Open in &{editor or 'QUILL'}\tCtrl+Shift+Q"


class ScanAfterwards:
    def afterwards_commands(self):
        return [("open_quill", open_label(self.editor_found()), self.open_in_quill)]

    def editor_found(self):
        if not hasattr(self, "_editor_found"):
            self._editor_found = editor_installed()
        return self._editor_found

    # -- names and folders --------------------------------------------------

    def document_summary(self):
        page = next((p for p in self.pages if p.corrected.strip()), None)
        return summarize(page.corrected) if page is not None else Summary()

    def suggested_file(self, extension):
        return suggested_name(self.document_summary(), date.today()) + extension

    def folders_path(self):
        return self.settings_path.with_name("folders.json")

    def suggested_folder(self):
        """The folder last used for this kind of document, or ""."""
        kind = self.document_summary().kind or "page"
        try:
            known = json.loads(self.folders_path().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return ""
        folder = known.get(kind, "") if isinstance(known, dict) else ""
        return folder if isinstance(folder, str) and Path(folder).is_dir() else ""

    def remember_folder(self, target):
        kind = self.document_summary().kind or "page"
        path = self.folders_path()
        try:
            known = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            known = {}
        if not isinstance(known, dict):
            known = {}
        known[kind] = str(Path(target).parent)
        try:
            with atomic_output(path) as temp:
                temp.write_text(json.dumps(known, indent=1), encoding="utf-8")
        except OSError:
            _log.warning("Could not remember the save folder.")

    def save_dialog_defaults(self, extension):
        """Keyword arguments for wx.FileDialog: the suggested name and folder."""
        return {
            "defaultFile": self.suggested_file(extension),
            "defaultDir": self.suggested_folder(),
        }

    def page_file(self, page, number, extension):
        """The suggested name for one page's text or image, from that page itself."""
        summary = summarize(page.corrected) if page.corrected.strip() else Summary()
        name = suggested_name(summary, date.today(), fallback=f"Scanned page {number}")
        if summary and len(self.pages) > 1:
            name += f" page {number}"
        return name + extension

    # -- one page: File > Save page text, File > Export > Save original page image

    def save(self, image):
        """Save the selected page's text (Ctrl+S) or its original image.

        Only the selected page: the name suggested, the dialog's title and the
        sentence afterwards all say which page, so nobody takes Ctrl+S for the
        whole document (File > Save all text is that).
        """
        page = self.current
        if page is None:
            return None
        number = self.pages.index(page) + 1
        what = "image" if image else "text"
        title = f"Save page {number} {what}"
        extension = ".png" if image else ".txt"
        with wx.FileDialog(
            self,
            title,
            wildcard="PNG image (*.png)|*.png" if image else "Plain text (*.txt)|*.txt",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
            defaultFile=self.page_file(page, number, extension),
            defaultDir=self.suggested_folder(),
        ) as dialog:
            if show_modal_dialog(dialog, title) != wx.ID_OK:
                return None
            target = Path(dialog.GetPath())
            self.remember_folder(target)
        try:
            if image:
                atomic_copy(page.image, target)
            else:
                with atomic_output(target) as temp:
                    temp.write_text(page.corrected, encoding="utf-8")
        except OSError:
            self.say("Save failed. Check the destination and available space.")
            return None
        self.say(f"Page {number} {what} saved.")
        return target

    # -- Open in QUILL --------------------------------------------------------

    def all_text(self):
        return "\n\n".join(p.corrected.strip() for p in self.pages if p.corrected.strip())

    def open_in_quill(self):
        text = self.all_text()
        if not text:
            self.say("There is no text yet to open. Scan and read a page first.")
            return
        folder = scan_paths.machine_file(self.settings_path, "Opened")
        target = folder / self.suggested_file(".txt")
        try:
            folder.mkdir(parents=True, exist_ok=True)
            with atomic_output(target) as temp:
                temp.write_text(text, encoding="utf-8")
        except OSError:
            self.say("Could not write the text to open. Check available disk space.")
            return
        where = self.open_with_editor(target)
        count = sum(1 for p in self.pages if p.corrected.strip())
        pages = f"{count} page{'s' if count != 1 else ''}"
        if where:
            self.say(f"Opening {pages} in {where}.")
            return
        if self.open_with_default(target):
            self.say(f"QUILL is not installed, so {pages} opened in your text editor. {GET_QUILL}")
        else:
            self.say(f"QUILL is not installed. The text is saved in {target}. {GET_QUILL}")

    def open_with_editor(self, target):
        try:
            from quill.ui.scribe_app_host import open_in_editor

            return open_in_editor(target)
        except Exception:  # noqa: BLE001 - a failed launch falls through to the next choice
            _log.exception("Could not open the text in an editor.")
            return ""

    def open_with_default(self, target):
        try:
            os.startfile(target)  # noqa: S606 - a .txt we just wrote, with its own handler
        except (AttributeError, OSError):
            return False
        return True
