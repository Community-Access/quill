"""The QUILL Scan menu bar: every menu and its rows, in the order they are read.

Each row is ``(key, label, handler)``; ``None`` is a separator. The key names the row in
``ScanWindow.commands`` (key -> ``wx.MenuItem``), which is how ``update()``
enables rows and how the context menus and the smoke scripts find them. A
feature adds its rows by spreading its own ``xxx_commands()`` into a menu here.
"""

import sys
from pathlib import Path

import wx

from quill.apps.scan_about import show_about
from quill.ui import app_context_help, menu_palette


class ScanMenus:
    def menu_table(self):
        """Every menu as ``(title, rows)``."""
        return [
            (
                "&File",
                [
                    ("open", "&Open scan session...\tCtrl+O", lambda: self.session(False)),
                    ("session", "Save scan &session...\tCtrl+Shift+S", lambda: self.session(True)),
                    *self.recovery_commands(),
                    ("text", "Save &text...\tCtrl+S", lambda: self.save(False)),
                    ("image", "Save ori&ginal page image...", lambda: self.save(True)),
                    ("share", "Safe &copy to share...", self.share_page),
                    *self.alt_text_commands(),
                    (
                        "document_text",
                        "Export corrected &document text...",
                        self.export_document_text,
                    ),
                    ("pdf", "Export searchable &PDF...", self.export_pdf),
                    ("working", "Save &working image copy...", self.export_working),
                    *self.revise_commands(),
                    *self.all_pages_commands(),
                    *self.scribe_file_commands(),
                    ("exit", "E&xit", self.Close),
                ],
            ),
            ("&Edit", [*self.edit_commands(), None, *self.find_commands()]),
            (
                "&View",
                [
                    ("editor", "Focus recognized &text\tCtrl+E", self.editor.SetFocus),
                    *self.tray.view_commands(),
                    ("focus_status", "Focus status items\tF6", self.context.focus_status),
                    ("copy_text", "Copy &page text", self.context.copy_page_text),
                    ("copy_status", "C&opy status", lambda: self.context.copy(self.status)),
                    (
                        "scribe_jobs",
                        "Scribe &conversions on this computer...",
                        self.open_scribe_jobs,
                    ),
                    ("status", "Report &status\tF9", self.report),
                    *self.repeat_commands(),
                ],
            ),
            (
                "&Scan",
                [
                    ("refresh", "&Refresh scanners\tF4", self.refresh),
                    ("details", "Scanner source detai&ls...", self.context.details),
                    ("clear_default", "Clear de&fault scanner", self.context.clear_default),
                    ("default", "Set as &default scanner", self.set_default),
                    ("scan", "Quick &scan and read\tF5", lambda: self.scan(True)),
                    ("get_ocr", "&Get Tesseract...", lambda: self.check_tesseract(True)),
                    ("ocr", "&OCR settings...", self.configure_ocr),
                    *self.compare_commands(),
                    *self.inbox_commands(),
                    *self.book_commands(),
                    ("feeder", "Scan from feeder...", self.choose_feeder),
                    ("check", "Chec&k this page...", self.check_page),
                    ("left", "Rotate working copy left", lambda: self.turn_page("left")),
                    ("right", "Rotate working copy right", lambda: self.turn_page("right")),
                    ("half", "Rotate working copy 180 degrees", lambda: self.turn_page("half")),
                    ("undo", "Undo working rotation", lambda: self.turn_page("undo")),
                    ("reset", "Reset working orientation", lambda: self.turn_page("reset")),
                    ("review", "Review and replace with retry text...", self.review_retry),
                    (
                        "retry",
                        "Recognize current &page",
                        lambda: self.recognize_page(self.current, retry=True),
                    ),
                    ("raw", "Scan &without OCR\tShift+F5", lambda: self.scan(False)),
                    ("cancel", "S&top scan\tEsc", self.cancel),
                ],
            ),
            (
                "&Help",
                [
                    (
                        "help",
                        "Context &help\tF1",
                        lambda: app_context_help.show_help(wx.Window.FindFocus() or self),
                    ),
                    ("guide", "Open &user guide...\tCtrl+F1", lambda: self.open_doc("userguide")),
                    ("keys", "&Keyboard reference...", lambda: self.open_doc("keyboard-reference")),
                    ("changes", "What’s &new...", lambda: self.open_doc("CHANGELOG")),
                    ("about", "&About QUILL Scan...", lambda: show_about(self)),
                ],
            ),
        ]

    def build_menu_bar(self):
        bar = wx.MenuBar()
        self.commands = {}
        for title, entries in self.menu_table():
            menu = wx.Menu()
            for entry in entries:
                if entry is None:
                    menu.AppendSeparator()
                    continue
                key, label, action = entry
                item = menu.Append(wx.ID_ANY, label)
                self.commands[key] = item
                self.Bind(wx.EVT_MENU, lambda e, k=key, fn=action: self.run_or_explain(k, fn), item)
            if title == "&Help":
                self._append_app_ai_menu(bar, "A&I")  # the family's AI menu, before Help
                self.palette_id = menu_palette.append_palette_row(self, menu)
            bar.Append(menu, title)
        self.SetMenuBar(bar)
        self.watch_edit_menu()

    def open_doc(self, stem):
        base = (
            Path(sys.executable).parent
            if getattr(sys, "frozen", False)
            else Path(__file__).resolve().parents[2] / "standalone" / "quillscan"
        )
        path = base / "docs" / (stem + ".html")
        if not path.is_file() or not wx.LaunchDefaultBrowser(path.as_uri()):
            self.say("Could not open the local guide. Check the docs folder.")
