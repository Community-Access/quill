"""Quill Inkwell -- abbreviation expansion everywhere, not just in QUILL.

QUILL has always expanded abbreviations inside its own editor. Inkwell is the
same feature, in every other application: type "addr" and a space in a browser,
a mail client, or a form, and the address you saved appears.

The point of it being part of the family rather than a separate product is that
there is exactly **one** library. Inkwell and QUILL read and write the same
``abbreviations.json`` in the same data directory -- add an abbreviation in
either and it works in both immediately, with no import, export, or sync.

The window is small on purpose: expansion is a background service, so Inkwell
lives in the system tray and its window is only where you manage the list. Its
clipboard history is off until turned on (:mod:`quill.apps.inkwell_clipboard`).

Bootstrap mirrors the other family apps: single-instance via ``core.ipc``, an
:class:`~quill.ui.app_shell.AppShellFrame` host for announcements, tray, and
the shared dialog contract.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import wx

from quill.apps import inkwell_first_task, release_channel_menu
from quill.apps.inkwell_ai import InkwellAiMixin
from quill.apps.inkwell_clipboard import InkwellClipboardMixin
from quill.apps.inkwell_clipboard_menu import InkwellClipboardMenuMixin
from quill.apps.inkwell_family import InkwellFamilyMixin
from quill.apps.inkwell_import import InkwellImportMixin
from quill.apps.inkwell_keys import InkwellKeysMixin
from quill.apps.inkwell_libraries import InkwellLibrariesMixin
from quill.apps.inkwell_list import InkwellListMixin
from quill.apps.inkwell_menu_rows import InkwellMenuRowsMixin
from quill.apps.inkwell_preference_save import InkwellPreferenceSaver
from quill.apps.inkwell_preferences import InkwellStartupMixin, open_preferences
from quill.apps.inkwell_prefix import InkwellPrefixMixin
from quill.apps.inkwell_suggestions import InkwellSuggestionsMixin
from quill.apps.inkwell_tools import InkwellToolsMixin
from quill.apps.inkwell_writing import InkwellWritingMixin
from quill.core.abbreviations import (
    AbbreviationLibrary,
    load_abbreviation_library,
)
from quill.core.app_version import describe_version, installed_version
from quill.core.expansion.settings import (
    InkwellSettings,
    load_settings,
    save_settings,
)
from quill.ui import app_sounds
from quill.ui.activity_menu_rows import append_activity_rows
from quill.ui.app_shell import AppShellFrame
from quill.ui.dpi import dip, dip_size
from quill.ui.inkwell_destination import InkwellDestinationMixin
from quill.ui.inkwell_expansion import InkwellExpansionMixin
from quill.ui.key_card import append_key_card_row
from quill.ui.menu_lifetime import pin_menu
from quill.ui.menu_palette import append_palette_row
from quill.ui.spoken_name import set_spoken_name
from quill.ui.whats_new import append_whats_new_rows

_TITLE = "Quill Inkwell"
_VERSION = "1.0.0"
_BUILD = 2  # this version's build (docs/release/RELEASE.md, "Build numbers")
_REPO = "Community-Access/quill"
_IPC_SLOT = "inkwell"


class QuillInkwellFrame(
    AppShellFrame,
    InkwellExpansionMixin,
    InkwellDestinationMixin,
    InkwellToolsMixin,
    InkwellPrefixMixin,
    InkwellKeysMixin,
    InkwellListMixin,
    InkwellMenuRowsMixin,
    InkwellClipboardMixin,
    InkwellClipboardMenuMixin,
    InkwellImportMixin,
    InkwellLibrariesMixin,
    InkwellStartupMixin,
    InkwellWritingMixin,
    InkwellAiMixin,
    InkwellFamilyMixin,
    InkwellSuggestionsMixin,
):
    """The manager window for a system-wide expander that runs in the tray."""

    def __init__(self, *, safe_mode: bool = False) -> None:
        self._init_app_shell(
            _TITLE, safe_mode=safe_mode, size=dip_size(None, 560, 420), app_id="inkwell"
        )
        from quill.core.paths import app_data_dir
        from quill.ui.window_menu import WindowManager

        self._data_dir: Path = app_data_dir()
        self._settings: InkwellSettings = load_settings(self._data_dir)
        self._preference_saver = InkwellPreferenceSaver(
            self._data_dir,
            self._task_manager,
            # Late-bound, so the announce in force when a save ends is the one used.
            lambda message: self._announce(message),
        )
        self._library: AbbreviationLibrary = load_abbreviation_library(self._data_dir)
        self._hook: Any = None
        self._windows = WindowManager(wx)
        # F1 context help with Inkwell's authored purpose catalogue. The app
        # shell just activated the shared engine with the generic resolver
        # (provider + dialog-contract hook + frame F1); re-activating swaps in
        # Inkwell's window-purpose resolver so the authored paragraphs lead
        # every answer instead of the generic sentence (GATE-INKWELL-HELP).
        from quill.core import inkwell_surface_help
        from quill.ui import app_context_help

        app_context_help.activate(inkwell_surface_help.purpose_for_title)
        # The family's AI rows read their keys from APP_KEYMAPS (codex.md Phase 3).
        self._apply_app_keymap("inkwell")
        self._build_menu_bar()
        self._build_main_panel()
        self._ensure_tray_icon(self._build_tray_menu, tooltip=_TITLE)
        # Show/hide, Quick Insert and Expand Word: none until chosen.
        self._start_inkwell_keys()
        self._start_inkwell_prefix()  # the Inkwell key: none until chosen (inkwell_prefix)
        self._start_clipboard_history()  # off until turned on (inkwell_clipboard)
        self._start_suggestions()  # from your typing: opt-in only (inkwell_suggestions)
        self.frame.Bind(wx.EVT_CLOSE, self._on_close)
        # Safe Mode means "do the minimum and touch nothing": a global keyboard
        # hook is exactly the kind of thing it exists to keep switched off.
        if safe_mode:
            self._announce("Safe Mode: system-wide expansion is off.")
        elif self._settings.expansion_enabled:
            wx.CallAfter(self._start_expansion)
        self._start_ipc_poll()
        self._refresh_status()
        from quill.core.settings_recovery import announce_later

        announce_later("Quill Inkwell", self._announce, wx.CallAfter)  # a damaged file, kept
        # Repair "start with Windows" written as the bare runtime exe (launch_heal).
        if not safe_mode:
            from quill.platform.windows import inkwell_startup, launch_heal

            heal = inkwell_startup.heal_launch_at_startup
            launch_heal.heal_in_background(self._task_manager, heal)

    # -- menus -------------------------------------------------------------------

    def _build_menu_bar(self) -> None:
        """File, Edit, View, Abbreviations, Clipboard, Tools, AI, Help (2026-12-28).

        Microsoft's order for the menus Word and Notepad share (rule 1), with
        Abbreviations and Clipboard between View and Tools as QUILL Cast has
        its own menus, and AI just before Help as in every small app. Menus
        hold commands; settings live in Preferences (Tools, Ctrl+,). The one
        setting that is also a command, pausing expansion, is a check item in
        Abbreviations, where people reach for it.
        """
        menu_bar = wx.MenuBar()

        file_menu = wx.Menu()
        exit_id = wx.NewIdRef()
        # File holds Back Up, Restore and Exit, and nothing else (IW-BAK-2).
        self._append_family_backup_rows(file_menu)  # moving computers (inkwell_family)
        file_menu.Append(exit_id, "E&xit\tCtrl+Q")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._exit_application(), id=exit_id)
        menu_bar.Append(file_menu, "&File")

        edit_menu = wx.Menu()
        self._append_edit_rows(edit_menu)  # Copy Expansion, Copy Unconfirmed Text
        menu_bar.Append(edit_menu, "&Edit")

        view_menu = wx.Menu()
        tray_id = wx.NewIdRef()
        view_menu.Append(tray_id, "Minimize to &Tray\tCtrl+W")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.toggle_window_to_tray(), id=tray_id)
        menu_bar.Append(view_menu, "&View")

        abbr_menu = wx.Menu()
        manage_id, quick_id = wx.NewIdRef(), wx.NewIdRef()
        self._edit_selected_id = wx.NewIdRef()
        self._new_from_clipboard_id = wx.NewIdRef()
        self._expand_now_id = wx.NewIdRef()
        abbr_menu.Append(manage_id, "&Manage Abbreviations...\tCtrl+M")
        abbr_menu.Append(self._edit_selected_id, "E&dit Abbreviation...\tCtrl+E")
        abbr_menu.Append(self._new_from_clipboard_id, "New from &Clipboard...\tCtrl+Shift+N")
        self._append_import_rows(abbr_menu)  # Import, Undo Last Import (inkwell_import)
        abbr_menu.AppendSeparator()
        abbr_menu.Append(quick_id, "&Quick Insert...\tCtrl+K")
        abbr_menu.Append(self._expand_now_id, "Expand the &Word I Just Typed\tCtrl+Alt+E")
        self._append_listening_rows(abbr_menu)  # Test Expansion Here, Statistics
        abbr_menu.AppendSeparator()
        self._install_libraries(abbr_menu)  # Libraries rows, and watching (inkwell_libraries)
        self._pause_item_id = pause = wx.NewIdRef()
        abbr_menu.AppendCheckItem(pause, "Expand in &Other Applications\tCtrl+Shift+E")
        abbr_menu.Check(self._pause_item_id, self._settings.expansion_enabled)
        self._append_learn_mode_row(abbr_menu)  # IW-SR-5; keeps its own id (inkwell_outcomes)
        self._append_suggestion_rows(abbr_menu)  # IW-SUG, a submenu (inkwell_suggestions)
        bind = self.frame.Bind
        bind(wx.EVT_MENU, lambda _e: self.open_manager(), id=manage_id)
        bind(wx.EVT_MENU, lambda _e: self.edit_selected_abbreviation(), id=self._edit_selected_id)
        bind(wx.EVT_MENU, lambda _e: self.new_from_clipboard(), id=self._new_from_clipboard_id)
        bind(wx.EVT_MENU, lambda _e: self.open_quick_insert(), id=quick_id)
        bind(wx.EVT_MENU, lambda _e: self.expand_now(), id=self._expand_now_id)
        bind(wx.EVT_MENU, self._on_pause_item, id=self._pause_item_id)
        menu_bar.Append(abbr_menu, "&Abbreviations")
        self._append_clipboard_menu(menu_bar)  # inkwell_clipboard_menu

        tools_menu = wx.Menu()
        prefs_id = wx.NewIdRef()  # Ctrl+, in every app (qc.md X-01); P is pasting
        tools_menu.Append(prefs_id, "&Preferences...\tCtrl+,")
        self.frame.Bind(wx.EVT_MENU, lambda _e: open_preferences(self), id=prefs_id)
        app_sounds.append_menu_item(self, tools_menu)  # Alt+Shift+M, family-wide
        self._append_tool_rows(tools_menu)  # the selection and writing tools (inkwell_tools)
        menu_bar.Append(tools_menu, "&Tools")
        # Ask, Which AI, Choose Your AI, Suggest Abbreviations and the accounts
        # (codex.md Phase 3, inkwell_ai.py). Just before Help, as
        # in every small app; A&I, not &AI: Alt+A is Abbreviations.
        self._append_app_ai_menu(menu_bar, "A&I")

        help_menu = wx.Menu()
        updates_id, about_id = wx.NewIdRef(), wx.NewIdRef()
        help_menu.Append(updates_id, "Check for &Updates...\tCtrl+Alt+U")
        append_palette_row(self, help_menu)  # qc.md X-01
        self.frame.Bind(
            wx.EVT_MENU,
            lambda _e: self.check_for_app_updates(
                repo_slug=_REPO,
                current_version=installed_version(_VERSION, build=_BUILD),
                app_key="inkwell",
            ),
            id=updates_id,
        )
        channel_id = release_channel_menu.append(self, help_menu, "inkwell", updates_id)
        # The family's one way to a person, and its news (qv.md, Q-N2), as everywhere.
        from quill.ui.support_menu import append_get_help_item

        append_get_help_item(
            self,
            help_menu,
            wx,
            source_app=_TITLE,
            app_version=installed_version(_VERSION, build=_BUILD),
            app_key="inkwell",
        )
        append_whats_new_rows(self, help_menu, "inkwell", _TITLE)  # What's New, Changelog
        card = "&Key Card\tAlt+Shift+/"  # the one-page card of the keys used most (#2217)
        append_key_card_row(self, help_menu, card, standalone_folder="inkwell", app_name=_TITLE)
        append_activity_rows(self, help_menu)  # F9, Shift+F9, Ctrl+F9 (FUX-04, IW-SEL-3)
        how_id = wx.NewIdRef()  # IW-CMD-4: answered from the user guide, on this computer
        help_menu.Append(how_id, "Ask Inkwell How &To...\tCtrl+F1")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.ask_inkwell_how(), id=how_id)
        help_menu.Append(about_id, "&About Quill Inkwell\tCtrl+Alt+I")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._show_about(), id=about_id)
        menu_bar.Append(help_menu, "&Help")

        self._windows.install(self.frame, menu_bar)
        self.frame.SetMenuBar(menu_bar)
        self._windows.register(self.frame, _TITLE)
        self._bind_command_states()  # dimmed while a menu is open (inkwell_list)
        self._keep_menu_ids(
            exit_id,
            tray_id,
            manage_id,
            self._edit_selected_id,
            self._new_from_clipboard_id,
            quick_id,
            self._expand_now_id,
            self._pause_item_id,
            prefs_id,
            how_id,
            updates_id,
            channel_id,
            about_id,
        )

    def _on_pause_item(self, event: wx.CommandEvent) -> None:
        if self._safe_mode:
            self.frame.GetMenuBar().Check(
                int(self._pause_item_id), self._settings.expansion_enabled
            )
            self._announce("Safe Mode is on, so expansion stays off.")
            return
        self.set_expansion_enabled(event.IsChecked())

    def _build_tray_menu(self, menu: wx.Menu) -> None:
        # Bound on the menu, not on the frame (#1465). A tray menu's commands
        # are routed through the menu that TaskBarIcon.PopupMenu was handed --
        # never through the app's frame -- so a handler bound on self.frame is a
        # row that silently does nothing when it is pressed.
        # The shared tray already supplies Show and Exit on either side.
        quick_id, toggle_id, note_id = wx.NewIdRef(), wx.NewIdRef(), wx.NewIdRef()
        menu.Append(quick_id, "&Quick Insert...")
        menu.Append(note_id, "Quick &Note...")  # IW-WRITE-4
        menu.AppendCheckItem(toggle_id, "Expand in Other &Applications")
        menu.Check(toggle_id, self._settings.expansion_enabled)
        menu.Enable(toggle_id, not self._safe_mode)
        menu.Bind(wx.EVT_MENU, lambda _e: self.open_quick_insert(), id=quick_id)
        menu.Bind(wx.EVT_MENU, lambda _e: self.open_quick_note(), id=note_id)
        menu.Bind(
            wx.EVT_MENU,
            lambda _e: self.set_expansion_enabled(not self._settings.expansion_enabled),
            id=toggle_id,
        )
        pin_menu(menu, quick_id, toggle_id, note_id, *self._append_suggestion_tray_rows(menu))

    # -- main panel --------------------------------------------------------------

    def _build_main_panel(self) -> None:
        panel = wx.Panel(self.frame)
        root = wx.BoxSizer(wx.VERTICAL)

        self._status_text = wx.StaticText(panel, label="")
        root.Add(self._status_text, 0, wx.ALL, 10)

        inkwell_first_task.build(self, panel, root)  # FUX-09: before the list, while empty
        self._list = wx.ListCtrl(panel, style=wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.BORDER_SUNKEN)
        self._list.SetName("Abbreviations")
        # Its own name, not the text before it (the status line, or the FUX-09 line).
        set_spoken_name(self._list, "Abbreviations")
        self._list.SetHelpText(
            "Your abbreviation library: each row is a trigger word, the start of "
            "what it expands to, and its category, with disabled entries marked. "
            "Enter edits the selected one; the Applications key or Shift+F10 "
            "opens a menu with Edit Abbreviation, Copy Expansion, New from "
            "Clipboard and Manage Abbreviations (Ctrl+M), where you add, delete "
            "and import. This list follows the same library QUILL's editor "
            "expands from."
        )
        self._list.InsertColumn(0, "Abbreviation", width=dip(self._list, 120))
        self._list.InsertColumn(1, "Expands to", width=dip(self._list, 290))
        self._list.InsertColumn(2, "Category", width=dip(self._list, 100))
        root.Add(self._list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        self._bind_list()  # Enter edits; the context menu (inkwell_list)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        manage_btn = wx.Button(panel, label="&Manage Abbreviations...")
        manage_btn.SetHelpText(
            "Open the Manage Abbreviations dialog: create, edit, delete, "
            "enable or disable entries, and import or export the whole "
            "library. Changes save immediately and work in QUILL too."
        )
        # Alt+N: Windows gives a menu's letter to a button sharing it (A&I).
        quick_btn = wx.Button(panel, label="Quick I&nsert...")
        quick_btn.SetHelpText(
            "Pick an abbreviation and have its expansion typed into the "
            "window you were just working in -- the way to use entries set "
            "to expand only manually. Also on Ctrl+K here, and from any "
            "program on the key you choose with File, Quick Insert Key."
        )
        manage_btn.Bind(wx.EVT_BUTTON, lambda _e: self.open_manager())
        quick_btn.Bind(wx.EVT_BUTTON, lambda _e: self.open_quick_insert())
        buttons.Add(manage_btn, 0, wx.RIGHT, 6)
        buttons.Add(quick_btn, 0)
        root.Add(buttons, 0, wx.ALL, 10)
        # Which AI is in use (codex.md decision 19); Enter opens Choose Your AI.
        self._build_ai_line(panel, root, border=10)

        panel.SetSizer(root)
        self._panel = panel
        self._reload_list()

    def _focus_initial_control(self) -> None:
        inkwell_first_task.focus_initial(self)

    def _reload_list(self) -> None:
        inkwell_first_task.reload(self)  # rows and their F1 (FUX-10), then the line (FUX-09)

    def _refresh_status(self) -> None:
        from quill.core.expansion.running_state import expansion_state

        count = len(self._library.abbreviations)
        state = expansion_state(**self._running_facts())
        text = f"{count} abbreviations. Expansion in other applications: {state}."
        self._status_text.SetLabel(text)
        self._set_status(text)

    # -- commands ----------------------------------------------------------------

    def set_expansion_enabled(self, enabled: bool) -> None:
        self._settings.expansion_enabled = enabled
        save_settings(self._data_dir, self._settings)
        if enabled:
            self._start_expansion()
            if self._hook is not None:
                self._hook.resume()
        elif self._hook is not None:
            self._hook.pause()
        self._announce("Expanding in other applications." if enabled else "Expansion paused.")
        self._refresh_status()

    def open_manager(self) -> None:
        from quill.ui.abbreviation_manager_dialog import AbbreviationManagerDialog

        dlg = AbbreviationManagerDialog(self.frame, self._library, self)
        self._show_modal_dialog(dlg.dialog, "Manage Abbreviations")
        dlg.close()
        self._library = load_abbreviation_library(self._data_dir)
        self._library_stamp = None
        self._reload_list()
        self._refresh_status()

    # -- lifecycle ---------------------------------------------------------------

    def _show_about(self) -> None:
        from quill.ui.about_notices import show_app_about

        show_app_about(
            self,
            f"{_TITLE} {describe_version(_VERSION, build=_BUILD)}\n\n"
            "Abbreviation expansion in every application, sharing one library "
            "with QUILL.\n\nFree, and part of the QuillVille family."
            "\n\nSupport: support@community-access.org",
            app="inkwell",
            app_name=_TITLE,
        )

    def _start_ipc_poll(self) -> None:
        """Poll the IPC queue: a second launch asks this one to come forward."""
        timer = wx.Timer(self.frame)
        self.frame.Bind(wx.EVT_TIMER, self._on_ipc_timer, timer)
        timer.Start(800)
        self._ipc_timer = timer

    def _on_ipc_timer(self, _event: object) -> None:
        from quill.core.ipc import drain_open_requests

        if drain_open_requests(slot=_IPC_SLOT):
            self._restore_from_tray()

    def _on_close(self, event: wx.CloseEvent) -> None:
        # Close keeps expansion running in the tray; File > Exit and the tray's Exit quit.
        if self._settings.close_to_tray and event.CanVeto() and not self._exit_requested:
            event.Veto()
            self.toggle_window_to_tray()
            self._announce("Quill Inkwell is still expanding, in the tray.")
            return
        self._stop_expansion()
        self._stop_clipboard_history()
        self._remove_tray_icon()  # a live tray icon kept the process running
        event.Skip()

    def _exit_application(self) -> None:
        self._stop_expansion()
        self._stop_clipboard_history()
        super()._exit_application()


def main() -> int:
    from quill.core.data_location import apply_pending_at_launch

    apply_pending_at_launch()  # queued Data Folder move, before any data read
    from quill.stability.safe_mode import should_enable_safe_mode

    safe_mode = should_enable_safe_mode(sys.argv[1:], os.environ)
    from quill.core.ipc import (
        enqueue_open_request,
        release_primary_instance,
        try_claim_primary_instance,
    )

    if not try_claim_primary_instance(slot=_IPC_SLOT):
        enqueue_open_request(None, slot=_IPC_SLOT)
        return 0

    from quill.core.paths import app_data_dir
    from quill.stability.logging_config import configure_logging

    log_listener = configure_logging(app_data_dir() / "logs")
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness

    enable_dpi_awareness()  # before the first window, or Windows stretches it (#1702)
    app = wx.App()
    frame = QuillInkwellFrame(safe_mode=safe_mode)
    frame._log_listener = log_listener
    frame._present_at_launch()  # the window, or the tray (inkwell_preferences.py)
    try:
        app.MainLoop()
    finally:
        try:
            frame._preference_saver.flush()
        finally:
            release_primary_instance(slot=_IPC_SLOT)
            log_listener.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
