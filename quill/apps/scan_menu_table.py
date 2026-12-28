"""The QUILL Scan menu bar: every menu and its rows, in the order they are read.

Ten menus (qs.md Part 3, and wv.md for Image): File, Edit, View, Scan, Page,
Image, Read, Batch, the family's AI menu and Help. A row is ``(key, label, handler)``; ``None`` is a
separator; ``Sub(label, rows)`` is a submenu; ``Toggle(key, label, option)`` is a
checkable row bound to one ``ScanOptions`` switch. ``Beta(row)`` is a row that is in
its menu only while Show beta features is checked (``show_beta_rows``). The key names the row in
``ScanWindow.commands`` (key -> ``wx.MenuItem``), which is how ``update()`` finds
rows and how the context menus, the tray and the smoke scripts reach them.

Features still offer their rows through their own ``xxx_commands()``; the table
places each by key and gives it the label it reads with here, so one place owns
the menu's words and its access keys. Every row has an access key that is unique
in its menu (``tests/unit/apps/test_scan_menus.py``).
"""

from dataclasses import replace
from typing import NamedTuple

import wx

from quill.apps.scan_about import show_about
from quill.apps.scan_afterwards import open_label
from quill.apps.scan_flatbeds import twain_switched
from quill.io.scanning.options import ScanOptions
from quill.ui import app_context_help, menu_palette


class Sub(NamedTuple):
    label: str
    rows: list


class Toggle(NamedTuple):
    key: str
    label: str
    option: str  # a ScanOptions field


class Beta(NamedTuple):
    """A row present only while Show beta features is checked (``row`` or ABSENT)."""

    row: tuple


#: A row placed by key that no feature offered.
ABSENT = ("absent",)

#: What each toggle says when it changes, on and off.
TOGGLE_SPEECH = {
    "second_model": (
        "When a page reads poorly, Scan will try a second model and keep the better reading.",
        "Scan will read each page with your chosen model only.",
    ),
    "read_while_scanning": (
        "Each page will be read aloud once it is read.",
        "Pages will not be read aloud.",
    ),
    "sound_cues": ("Sound cues on.", "Sound cues off."),
    "background_read": (
        "Pages waiting to be read will be read while Scan is idle.",
        "Waiting pages will be read only when you ask.",
    ),
    "pause_speak": (
        "Pausing on a page will say its summary and description.",
        "Pausing on a page will say nothing more.",
    ),
    "summary_first": (
        "Letters, bills and receipts will be summarized first.",
        "Pages will be read without a summary.",
    ),
    "auto_turn": (
        "Scan will turn pages that read better another way up.",
        "Scan will read pages the way they were scanned.",
    ),
    "placement_warnings": (
        "Scan will say when the paper looks cut off or tilted.",
        "Scan will not comment on placement.",
    ),
    "skip_blank": (
        "Blank pages will be skipped. Ctrl+Z brings one back.",
        "Every page will be read, even ones that look blank.",
    ),
    "book_mode": (
        "Book mode on. F5 scans the next book page.",
        "Book mode off. F5 scans a page.",
    ),
    "ask_before_ai": (
        "Scan will ask before sending anything to AI.",
        "Scan will not ask before sending to AI. Sensitive card sides are still never sent.",
    ),
    "ask_before_removing": (
        "Scan will ask before removing a page, and whether to delete its picture file.",
        "Delete removes a page at once. Ctrl+Z brings it back.",
    ),
    "ask_about_subfolders": (
        "Scan will ask whether to add the folders inside a folder you add.",
        "Scan will not ask about the folders inside a folder you add.",
    ),
    "include_subfolders": (
        "When Scan does not ask, the folders inside a folder you add are added too.",
        "When Scan does not ask, only the pictures directly in a folder are added.",
    ),
    "remove_picture_files": (
        "When Scan does not ask, a removed page's picture file goes to the Recycle Bin too.",
        "A removed page's picture file is kept.",
    ),
    "beta_features": (
        "Beta features are on. Perspective Connect jobs is in the Scan menu.",
        "Beta features are off.",
    ),
    "use_twain": (
        "Scan will also list TWAIN drivers. Press F4 to look for them.",
        "Scan will use Windows scanning (WIA) only, and will not start TWAIN drivers.",
    ),
    "spell_as_you_type": (
        "Spelling will be checked as you type in the page text.",
        "Spelling will be checked only when you ask.",
    ),
    "read_after_scan": (
        "Pages will be read after scanning.",
        "Pages will be kept as pictures only. Shift+F5 scans and reads one page.",
    ),
}

#: Shift+F5's label follows the reading toggle: it always scans the other way.
RAW_LABELS = ("Scan &without reading\tShift+F5", "Scan and &read once\tShift+F5")


class ScanMenus:
    #: Defaults until the window loads its own (and for stand-in test windows).
    options = ScanOptions()
    options_path = None

    def feature_rows(self):
        """Every row the features offer, by key: (label, handler)."""
        rows = [
            *self.session_commands(),
            *self.recovery_commands(),
            *self.alt_text_commands(),
            *self.revise_commands(),
            *self.all_pages_commands(),
            *self.scribe_file_commands(),
            *self.tray.view_commands(),
            *self.repeat_commands(),
            *self.compare_commands(),
            *self.inbox_commands(),
            *self.book_commands(),
            *self.proofread_commands(),
            *self.afterwards_commands(),
            *self.arrivals_commands(),
            *self.describe_commands(),
            *self.system_commands(),
            *self.camera_commands(),
            *self.phone_wifi_commands(),
            *self.portable_phone_commands(),
            *self.connect_commands(),
            *self.diagnose_commands(),
            *self.settings_commands(),
            *self.failed_jobs_commands(),
        ]
        return {key: (label, action) for key, label, action in rows}

    def menu_table(self):
        """Every menu as ``(title, rows)``."""
        found = self.feature_rows()

        def row(key, label):
            # A feature a window does not offer (a stand-in, say) leaves no row.
            return (key, label, found[key][1]) if key in found else ABSENT

        return [
            (
                "&File",
                [
                    row("new_session", "&New session\tCtrl+N"),
                    ("open", "&Open session...\tCtrl+O", lambda: self.session(False)),
                    row("session_library", "Search session &library..."),
                    ("session", "Save &session...\tCtrl+Shift+S", lambda: self.session(True)),
                    row("save_library", "Save to session librar&y"),
                    row("recover", "&Recover interrupted session..."),
                    None,
                    ("text", "Save page &text...\tCtrl+S", lambda: self.save(False)),
                    ("pdf", "Export as &PDF...", self.export_pdf),
                    ("document_text", "Save &all text...", self.export_document_text),
                    row("open_quill", open_label(self.editor_found())),
                    Sub(
                        "&Export",
                        [
                            row("all_pages", "Save all pages and te&xt..."),
                            ("image", "Save &original page image...", lambda: self.save(True)),
                            ("working", "Save &working image copy...", self.export_working),
                            (
                                "page_images",
                                "Export selected page i&mages...",
                                self.export_page_images,
                            ),
                            ("share", "Safe &copy to share...", self.share_page),
                            None,
                            row("scribe_page", "Convert page &image with Scribe for Documents..."),
                            row("scribe_file", "Convert saved &file with Scribe for Documents..."),
                            (
                                "scribe_jobs",
                                "Scribe co&nversions on this computer...",
                                self.open_scribe_jobs,
                            ),
                            None,
                            row("recovery_keep", "Recovery chec&kpoints..."),
                        ],
                    ),
                    None,
                    # Every QUILL app's settings in one file, for moving to a new
                    # computer: the same file as QuillVille's and the other apps'.
                    (
                        "family_backup",
                        "&Back up family settings...	Ctrl+Shift+F10",
                        self.back_up_family_settings,
                    ),
                    (
                        "family_restore",
                        "Restore fa&mily settings...	Ctrl+Shift+F11",
                        self.restore_family_settings,
                    ),
                    None,
                    ("exit", "E&xit", self.Close),
                ],
            ),
            (
                "&Edit",
                [
                    *self.edit_commands(),
                    None,
                    *self.find_commands(),
                    None,
                    Sub("&Spelling", self.spelling_rows()),
                ],
            ),
            (
                "&View",
                [
                    ("editor", "Focus page &text\tCtrl+E", self.editor.SetFocus),
                    row("next_area", "&Next area\tF6"),
                    row("previous_area", "&Previous area\tShift+F6"),
                    row("page_labels", "Page &labels..."),
                    ("status", "Report st&atus\tF9", self.report),
                    ("copy_status", "C&opy status", lambda: self.context.copy(self.status)),
                    row("repeat", "&Repeat last message\tShift+F12"),
                    None,
                    row("tray_settings", "System tray pr&eferences..."),
                    row("scan_key", "Scan &key for any program..."),
                    row("tray_hide", "&Minimize to tray"),
                ],
            ),
            (
                "&Scan",
                [
                    ("scan", "&Scan\tF5", lambda: self.go(self.options.read_after_scan)),
                    ("raw", RAW_LABELS[0], lambda: self.go(not self.options.read_after_scan)),
                    Toggle("read_toggle", "&Read pages after scanning", "read_after_scan"),
                    None,
                    row("book", "Scan next &book page\tCtrl+Shift+F5"),
                    Toggle("book_toggle", "Boo&k mode: F5 scans the next book page", "book_mode"),
                    ("feeder", "Scan from &feeder...", self.choose_feeder),
                    row("camera", "Capture from ca&mera...\tCtrl+Shift+C"),
                    row("selfie", "Take a selfie with Face &in View..."),
                    Sub(
                        "From your p&hone",
                        [
                            row("receive_phone", "Receive over &Wi-Fi..."),
                            row("phone_folder", "&Phone folder..."),
                            row("connected_phone", "&Connected phone photos..."),
                        ],
                    ),
                    Beta(row("connect_jobs", "Perspective Co&nnect jobs (beta)...")),
                    Beta(row("connect_send", "Sen&d text to Perspective Connect (beta)...")),
                    row("preset_run", "Scan with saved &preset..."),
                    (
                        "scanner_profiles",
                        "M&anage scanner profiles...",
                        self.manage_scanner_profiles,
                    ),
                    ("timed_scan", "Timed flatbed se&quence...", self.start_timed_flatbed),
                    ("cancel", "S&top\tEsc", self.cancel),
                    None,
                    Sub(
                        "Scanning &options",
                        [
                            Toggle(
                                "turn_toggle",
                                "&Turn pages that are sideways or upside down",
                                "auto_turn",
                            ),
                            Toggle(
                                "place_toggle",
                                "Say when the paper looks badly &placed",
                                "placement_warnings",
                            ),
                            Toggle("blank_toggle", "Skip &blank pages", "skip_blank"),
                            Toggle(
                                "aloud_toggle",
                                "Read each page &aloud when it is read",
                                "read_while_scanning",
                            ),
                            Toggle("sound_toggle", "Play &sound cues", "sound_cues"),
                            Toggle(
                                "background_toggle",
                                "Read waiting pages in the bac&kground",
                                "background_read",
                            ),
                            Toggle(
                                "pause_toggle",
                                "Say a page's summary and description when I pa&use on it",
                                "pause_speak",
                            ),
                            Toggle(
                                "summary_toggle",
                                "Say a short summary &first for letters and bills",
                                "summary_first",
                            ),
                            Toggle(
                                "remove_ask_toggle",
                                "Ask before re&moving a page",
                                "ask_before_removing",
                            ),
                            Toggle(
                                "remove_file_toggle",
                                "Also &delete a removed page's picture file, when not asked",
                                "remove_picture_files",
                            ),
                            Toggle(
                                "subfolder_ask_toggle",
                                "Ask about subfolders when adding a fo&lder",
                                "ask_about_subfolders",
                            ),
                            Toggle(
                                "subfolder_include_toggle",
                                "Add a folder's subfolders too, &when not asked",
                                "include_subfolders",
                            ),
                            Toggle(
                                "ai_ask_toggle",
                                "Ask before sending to A&I",
                                "ask_before_ai",
                            ),
                            None,
                            Toggle("beta_toggle", "Show b&eta features", "beta_features"),
                            None,
                            row("scan_settings", "Library and processing settin&gs..."),
                            ("data_folder", "Data folde&r...", self.open_data_folder),
                        ],
                    ),
                    Sub(
                        "S&canners",
                        [
                            ("refresh", "&Refresh scanners\tF4", self.refresh),
                            ("default", "Set as &default scanner", self.set_default),
                            ("clear_default", "&Clear default scanner", self.context.clear_default),
                            ("details", "Scanner deta&ils...", self.context.details),
                            (
                                "printers",
                                "&Windows Printers and scanners...",
                                lambda: self.source.open_printers(),
                            ),
                            row("preset_save", "Save this scanner as a &preset..."),
                            None,
                            Toggle("twain_toggle", "Also list &TWAIN drivers", "use_twain"),
                        ],
                    ),
                ],
            ),
            (
                "&Page",
                [
                    ("check", "Chec&k this page...", self.check_page),
                    # QUILL's Copy All key (rule 2): the page is the whole text in the box.
                    ("copy_text", "&Copy page text\tCtrl+F8", self.context.copy_page_text),
                    row("page_info", "Page &information...\tAlt+Enter"),
                    ("mail_review", "Review &mail fields...", self.review_mail_fields),
                    (
                        "page_metadata",
                        "Edit page metadata and &bookmark...",
                        self.edit_page_metadata,
                    ),
                    row("alt_text", "Alternative &text for page image..."),
                    Sub(
                        "Describ&e",
                        [
                            row("describe", "&Describe this page...\tCtrl+D"),
                            row(
                                "copy_described",
                                "&Copy picture with description...\tCtrl+Shift+D",
                            ),
                            row("save_described", "&Save described picture..."),
                            None,
                            row("description_type", "Description t&ype..."),
                            row("description_wording", "Description &wording..."),
                        ],
                    ),
                    None,
                    # Page order only. The picture tools moved to Image (wv.md).
                    Sub(
                        "&Arrange",
                        [
                            row("move_page", "&Move to position..."),
                            row("insert_page", "&Insert image before this page..."),
                            row("rescan_page", "Re&scan this page..."),
                            row("remove_page", "Remo&ve this page..."),
                            row("undo_move", "&Undo last arrangement"),
                        ],
                    ),
                    Sub(
                        "Card si&des",
                        [
                            row("front", "&Start a card pair with this page as the front..."),
                            row("back", "Choose the &back for this front..."),
                            row("swap_sides", "S&wap front and back"),
                            None,
                            row("side_bounds", "Suggest padded side &crop..."),
                            row("mask", "Suggest &mask region..."),
                            row("outline", "Review local border &diagram..."),
                            row("card_ai", "Check redacted copy with &AI..."),
                            row("pair_pdf", "&Export pair as PDF..."),
                        ],
                    ),
                ],
            ),
            ("I&mage", self.image_menu_rows()),  # Alt+M: the AI menu owns Alt+I
            (
                "&Read",
                [
                    (
                        "retry",
                        "&Read this page again",
                        lambda: self.recognize_page(self.current, retry=True),
                    ),
                    ("review", "&Use the second reading...", self.review_retry),
                    None,
                    # Off the F8 row, which is QUILL's selection row (scan_proofread.py).
                    row("next_check", "&Next line to check\tCtrl+Alt+."),
                    row("previous_check", "&Previous line to check\tCtrl+Alt+,"),
                    row("spell_word", "Spe&ll the word at the cursor\tCtrl+Alt+;"),
                    row("next_heading", "Next &heading\tF11"),
                    row("previous_heading", "Previous h&eading\tShift+F11"),
                    row("add_bookmark", "Add &bookmark at cursor"),
                    # F2 and Shift+F2: Next and Previous Bookmark in QUILL (rule 2).
                    row("next_bookmark", "Next boo&kmark\tF2"),
                    row("previous_bookmark", "Previous bookmark (&q)\tShift+F2"),
                    row("next_sentence", "Ne&xt sentence"),
                    row("previous_sentence", "&Jump to previous sentence"),
                    row("text_location", "Locate text on page p&icture"),
                    row("picture_location", "Find text in picture b&y region"),
                    ("review_table", "Review &table...", self.review_table),
                    None,
                    row("compare", "&Compare reading models on this page..."),
                    row("diagnose_blank", "&Diagnose blank page...\tCtrl+Shift+B"),
                    None,
                    row("revise", "Re&vise this copy with AI..."),
                    row("online_ocr", "Try &online OCR..."),
                    None,
                    Toggle(
                        "second_toggle",
                        "Try a &second model when a page reads poorly",
                        "second_model",
                    ),
                    None,
                    ("ocr", "Reading &models and settings...", self.configure_ocr),
                    ("get_ocr", "&Get Tesseract...", lambda: self.check_tesseract(True)),
                ],
            ),
            (
                "&Batch",
                [
                    row("import_images", "&Add files...\tCtrl+Shift+O"),
                    row("folder_documents", "Save folder as separate &documents..."),
                    row("paste_picture", "&Paste a picture as a page\tCtrl+Shift+V"),
                    row("batch_report", "&Batch report..."),
                    ("watch_folders", "Watch &folders (preview)...", self.open_scan_watch_dialog),
                    row("ocr_chosen", "&Read selected pages..."),
                    row("ocr_all", "Read all &waiting pages"),
                    row("inbox_review", "Re&view batch pages..."),
                    row("failed_jobs", "Failed recognition &jobs..."),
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
                    # The one-page card of the keys used most (#2217); C, not K.
                    ("key_card", "Key &card...\tAlt+Shift+/", lambda: self.open_key_card()),
                    ("keys", "&Keyboard reference...", lambda: self.open_doc("keyboard-reference")),
                    ("changes", "What’s &new...	Ctrl+Shift+F1", self.open_whats_new_page),
                    ("changelog", "Chan&gelog...	Alt+Shift+F12", self.open_changelog_page),
                    row("check_pc", "Check this &PC..."),
                    row("face_model", "Get the &face model for Face in View..."),
                    None,
                    ("updates", "Check for up&dates...\tCtrl+Alt+U", self.check_for_updates),
                    # Family messages (qv.md, Q-N2). L: the palette row takes M.
                    ("family_news", "Fami&ly news...\tCtrl+Alt+PageDown", self.open_family_news),
                    ("report_issue", "Report an &issue...\tCtrl+Alt+F2", self.report_issue),
                    ("email_support", "&Email support...", self.email_support),
                    None,
                    ("about", "&About QUILL Scan...", lambda: show_about(self)),
                ],
            ),
        ]

    def build_menu_bar(self):
        bar = wx.MenuBar()
        self.commands = {}
        self.toggles = {}
        self.beta_rows = []  # (menu, item, position), every one attached until show_beta_rows
        self.beta_shown = True
        channel_ref = None
        for title, entries in self.menu_table():
            menu = wx.Menu()
            self.fill_menu(menu, entries)
            if title == "&Help":
                self._append_app_ai_menu(bar, "A&I")  # the family's AI menu, before Help
                self.palette_id = menu_palette.append_palette_row(self, menu)
                channel_ref = self.append_release_channel(menu)
            bar.Append(menu, title)
        from quill.ui.menu_lifetime import replace_menu_bar

        replace_menu_bar(self, bar)  # and destroy the old bar
        # Reserved for as long as its row is on the bar; replace_menu_bar
        # unbound the old row's id above, so dropping the old ref is safe.
        self.release_channel_ref = channel_ref
        self.watch_edit_menu()
        self.show_toggles()
        self.show_beta_rows()

    def fill_menu(self, menu, entries):
        for entry in entries:
            if entry is ABSENT or (isinstance(entry, Beta) and entry.row is ABSENT):
                continue
            if isinstance(entry, Beta):
                self.fill_menu(menu, [entry.row])
                position = menu.GetMenuItemCount() - 1
                self.beta_rows.append((menu, menu.FindItemByPosition(position), position))
                continue
            if entry is None:
                menu.AppendSeparator()
            elif isinstance(entry, Sub):
                submenu = wx.Menu()
                self.fill_menu(submenu, entry.rows)
                menu.AppendSubMenu(submenu, entry.label)
            elif isinstance(entry, Toggle):
                item = menu.AppendCheckItem(wx.ID_ANY, entry.label)
                self.commands[entry.key] = item
                self.toggles[entry.key] = entry.option
                self.Bind(wx.EVT_MENU, lambda e, t=entry: self.flip_option(t.option), item)
            else:
                key, label, action = entry
                item = menu.Append(wx.ID_ANY, label)
                self.commands[key] = item
                self.Bind(wx.EVT_MENU, lambda e, k=key, fn=action: self.run_or_explain(k, fn), item)

    def show_toggles(self):
        """Check each toggle row as its option stands, and label Shift+F5 to match."""
        for key, option in self.toggles.items():
            self.commands[key].Check(bool(getattr(self.options, option)))
        if "raw" in self.commands:
            self.commands["raw"].SetItemLabel(RAW_LABELS[0 if self.options.read_after_scan else 1])

    def show_beta_rows(self):
        """Take the beta rows out of their menus, or put them back where they were.

        Removed rather than rebuilt: each row keeps its item, its ID and its
        binding, so ``commands`` stays true and nothing else has to know.
        """
        wanted = bool(self.options.beta_features)
        if wanted == self.beta_shown:
            return
        if wanted:
            for menu, item, position in self.beta_rows:
                menu.Insert(position, item)
        else:
            for menu, item, _position in reversed(self.beta_rows):
                menu.Remove(item)
        self.beta_shown = wanted

    def flip_option(self, option):
        """Turn one option over, keep it, and say what it now means."""
        stop = getattr(self, "stop_timed_flatbed", None)
        stopped = stop(announce=False) if stop is not None else False
        value = not getattr(self.options, option)
        self.options = replace(self.options, **{option: value})
        try:
            if self.options_path is not None:
                self.options.save(self.options_path)
        except OSError:
            self.say("Could not save that setting. It applies until Scan closes.")
        self.show_toggles()
        self.show_beta_rows()
        on, off = TOGGLE_SPEECH.get(option, ("On.", "Off."))
        message = on if value else off
        if option == "use_twain":
            message += twain_switched(self, value)
        if stopped:
            message += " Timed scanning stopped. Captured pages are kept."
        self.say(message)

    def open_doc(self, stem):
        path = self._docs_folder() / (stem + ".html")
        if not path.is_file() or not wx.LaunchDefaultBrowser(path.as_uri()):
            self.say("Could not open the local guide. Check the docs folder.")
