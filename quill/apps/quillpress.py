"""QuillPress -- a standalone, screen-reader-first WordPress application.

The WordPress and form engines live in ``quill/core/wordpress``,
``quill/ui/wordpress_*``, ``quill/core/forms`` and ``quill/ui/forms_*``.
This module owns only the standalone app shell, editor, menu, command palette,
and host callbacks.
"""

from __future__ import annotations

import os
import sys
import webbrowser
from collections.abc import Callable
from pathlib import Path
from typing import Any

import wx

from quill.apps.quillpress_family import QuillPressFamilyMixin
from quill.core.paths import app_data_dir
from quill.ui import wordpress_press_word
from quill.ui.app_shell import AppShellFrame
from quill.ui.dpi import dip_size
from quill.ui.forms_commands import FormsCommands
from quill.ui.hosted_ai_app_adapter import AppAiMixin
from quill.ui.hosted_ai_commands import HostedAiMixin
from quill.ui.palette import CommandPaletteDialog
from quill.ui.wordpress_commands import WordPressCommands
from quill.ui.wordpress_media_host import read_clipboard_png
from quill.ui.wordpress_press_workflows import start_home, waiting_rows, workflow_commands
from quill.ui.wordpress_workbench_window import open_workbench

_TITLE = "QuillPress"

#: What this app is, granted to itself at start. Form Payments depends on the
#: other two, so all three are named.
PRODUCT_FEATURES: frozenset[str] = frozenset({
    "core.wordpress",
    "core.forms",
    "core.forms_payments",
})
_VERSION = "1.0.0"
_BUILD = 1
_REPO = "Community-Access/quill"
_IPC_SLOT = "quillpress"

REQUIRED_COMPONENTS: tuple[str, ...] = ()
OPTIONAL_COMPONENTS: tuple[str, ...] = ()


class QuillPressHost:
    """QuillPress's editor surface, as the shared WordPress commands see it."""

    press_workflows = True

    def press_refresh_waiting(self) -> None:
        self._app.refresh_waiting()

    def __init__(self, app: QuillPressFrame) -> None:
        self._app = app
        self.press_open = True
        self.press_preflight = True
        self.press_copy_link = True
        self.press_undo_minutes = 5

    @property
    def press_feedback(self) -> str:
        return str(self._app.settings.action_feedback)

    @property
    def parent(self) -> wx.Frame:
        return self._app.frame

    def show_modal(self, dialog: Any, label: str) -> int:
        from quill.ui.dialog_contract import show_modal_dialog

        return int(show_modal_dialog(dialog, label))

    def announce(self, text: str) -> None:
        self._app._announce(text)

    def run_task(
        self,
        name: str,
        func: Callable[[], Any],
        on_success: Callable[[Any], None],
        on_failure: Callable[[BaseException], None],
    ) -> None:
        self._app._task_manager.submit(
            name,
            func,
            on_success=lambda _op, result: on_success(result),
            on_failure=lambda _op, exc: on_failure(exc),
        )

    def current_path(self) -> Path | None:
        return self._app.path

    def current_text(self) -> str:
        return str(self._app.control.GetValue())

    def replace_text(self, text: str) -> None:
        self._app.control.SetValue(text)
        self._app.control.SetInsertionPoint(0)

    def insert_text(self, text: str) -> None:
        self._app.control.WriteText(text)

    def selected_text(self) -> str:
        return str(self._app.control.GetStringSelection())

    def caret_offset(self) -> int:
        return int(self._app.control.GetInsertionPoint())

    def go_to_offset(self, offset: int) -> None:
        self._app.control.SetInsertionPoint(offset)
        self._app.control.ShowPosition(offset)
        self._app.control.SetFocus()

    def focus_editor(self) -> None:
        self._app.control.SetFocus()

    def press_select(self, start: int, end: int) -> None:
        self._app.control.SetFocus()
        self._app.control.SetSelection(start, end)
        self._app.control.ShowPosition(start)

    def set_caret(self, offset: int) -> None:
        self._app.control.SetInsertionPoint(offset)

    def open_path(self, path: Path) -> None:
        self._app.open_local_path(path)

    def save_current(self) -> bool:
        return self._app.save_as() if self._app.path is None else self._app.save_local()

    def clipboard_text(self) -> str:
        if not wx.TheClipboard.Open():
            return ""
        try:
            data = wx.TextDataObject()
            if not wx.TheClipboard.GetData(data):
                return ""
            return str(data.GetText())
        finally:
            wx.TheClipboard.Close()

    def set_clipboard_text(self, text: str) -> None:
        self.press_copy_address(text)

    def press_copy_address(self, text: str) -> bool:
        if not wx.TheClipboard.Open():
            return False
        try:
            return bool(wx.TheClipboard.SetData(wx.TextDataObject(text)))
        finally:
            wx.TheClipboard.Close()

    def open_in_browser(self, url: str) -> None:
        from quill.ui.wordpress_host import open_checked

        open_checked(url, self.announce, webbrowser.open)

    def clipboard_image_png(self) -> bytes | None:
        return read_clipboard_png()

    def ai_describe_image(
        self,
        path: Path,
        question: str,
        on_done: Callable[[str], None],
        on_error: Callable[[str], None],
    ) -> bool:
        from quill.ui.wordpress_media_host import ask_editor_ai

        return ask_editor_ai(self._app, path, question, on_done, on_error)

    def ai_editor(self) -> Any:
        return self._app

    def start_repeating(self, seconds: float, callback: Callable[[], None]) -> Callable[[], None]:
        # The host contract is "every *seconds*" (autosave, offline-queue retry):
        # the shared wx.Timer, not a one-shot CallLater that fires only once.
        from quill.ui.main_frame_wordpress import start_wx_repeating

        return start_wx_repeating(self._app.frame, seconds, callback)


class QuillPressFrame(QuillPressFamilyMixin, AppShellFrame, AppAiMixin):
    """The standalone QuillPress editor and WordPress command shell."""

    _AI_APP = "quillpress"
    _AI_AGENT_NAME = "QuillPress"
    #: This app has a document, so an answer can go into it.
    _insert_below = HostedAiMixin._insert_below

    def __init__(self, *, safe_mode: bool = False) -> None:
        self._init_app_shell(
            _TITLE,
            safe_mode=safe_mode,
            size=dip_size(None, 980, 720),
            app_id="quillpress",
        )
        # This app IS WordPress and Forms: the editor's release gate on them
        # (pulled out of QUILL on 2026-12-25) must not apply here, nor a
        # profile that turned one off. Safety locks still apply.
        self.features.grant_product_features(PRODUCT_FEATURES)
        self.bind_app_close()  # no teardown of its own; an open modal still ends first
        self.path: Path | None = None
        # F1: QuillPress's authored purposes lead every answer
        # (GATE-QUILLPRESS-HELP); the shell activated the generic resolver.
        from quill.core import quillpress_surface_help
        from quill.ui import app_context_help

        app_context_help.activate(quillpress_surface_help.purpose_for_title)
        panel = wx.Panel(self.frame)
        panel.SetName("QuillPress editor")
        # The label is built immediately before the control: on wxMSW that is
        # where a screen reader takes the control's name from.
        label = wx.StaticText(panel, label="Document")
        self.control = wx.TextCtrl(
            panel,
            value="",
            style=wx.TE_MULTILINE | wx.TE_RICH2 | wx.TE_PROCESS_TAB,
        )
        self.control.SetName("Document")
        self.control.SetHelpText(
            "The text of the WordPress page or post you are writing. QuillPress keeps it on "
            "this computer until you choose Save Draft to Site or Publish."
        )

        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(label, 0, wx.LEFT | wx.TOP, 4)
        root.Add(self.control, 1, wx.EXPAND)
        self.waiting_label = wx.StaticText(panel, label="Waiting sends")
        self.waiting = wx.ListBox(panel)
        self.waiting.SetName("Waiting sends")
        self.waiting.SetHelpText(
            "Drafts and publications still waiting to reach a site, for example while you are "
            "offline. Open Local Draft lets you review one."
        )
        self.waiting_label.Hide()
        root.Add(self.waiting_label, 0, wx.LEFT | wx.TOP, 4)
        self.waiting.Hide()
        root.Add(self.waiting, 0, wx.EXPAND | wx.ALL, 4)
        panel.SetSizer(root)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        self.frame.SetSizer(outer)

        self.control.Bind(wx.EVT_TEXT, lambda _e: self._set_status("Document modified"))
        self.control.SetInsertionPoint(0)

        self._host = QuillPressHost(self)
        data_dir = app_data_dir()
        self._wordpress_commands = WordPressCommands(
            self._host, data_dir=data_dir, opener=self.open_in_browser
        )
        self._forms_commands = FormsCommands(self._host)

        self._apply_app_keymap("quillpress")
        self._build_menu()
        self._register_commands()
        self.control.SetFocus()

    def refresh_waiting(self) -> None:
        if not self.waiting:  # destroyed: QuillPress was quit from Connect at launch
            return
        rows = waiting_rows(self._wordpress_commands)
        if list(self.waiting.GetStrings()) == rows:
            return
        if not rows and self.waiting.HasFocus():
            self.control.SetFocus()
        self.waiting.Set(rows)
        self.waiting_label.Show(bool(rows))
        self.waiting.Show(bool(rows))
        self.waiting.GetParent().Layout()
        bar = self.frame.GetStatusBar()
        if bar:
            if bar.GetFieldsCount() == 1:
                bar.SetFieldsCount(2)
            bar.SetStatusText(f"Waiting sends: {len(rows)}" if rows else "", 1)

    def _binding_for(self, command_id: str) -> str:
        return super()._binding_for(command_id) or ""

    def _build_menu(self) -> None:
        menu_bar = wx.MenuBar()

        file_menu = wx.Menu()
        rows = (
            ("&New Post...\tCtrl+N", self._wordpress_commands.cmd_new_post),
            ("New Pa&ge...", self._wordpress_commands.cmd_new_page),
            (
                self._menu_label("&Open Page or Post...", "wordpress.open"),
                self._wordpress_commands.cmd_open,
            ),
            (
                self._menu_label("Open Do&cument as Page...", "press.document"),
                self._open_document,
            ),
            ("Save Local &As...\tCtrl+S", self.save_as),
            ("Save &Draft to Site", self._wordpress_commands.cmd_save_draft),
            ("&Publish or Update...", self._wordpress_commands.cmd_publish),
            ("&Schedule Publish...", self._wordpress_commands.cmd_schedule),
            ("&WordPress Workbench...", self.open_workbench),
        )
        for label, handler in rows:
            item = file_menu.Append(wx.ID_ANY, label)
            self.frame.Bind(wx.EVT_MENU, lambda _e, fn=handler: fn(), item)
        self._append_family_backup_rows(file_menu)
        exit_item = file_menu.Append(wx.ID_ANY, "E&xit\tCtrl+Q")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.exit_app(), exit_item)
        menu_bar.Append(file_menu, "&File")

        edit_menu = wx.Menu()
        undo = edit_menu.Append(wx.ID_ANY, self._menu_label("&Undo Publish...", "press.undo"))
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._undo(), undo)
        minutes = edit_menu.Append(
            wx.ID_ANY, self._menu_label("Undo Publish &Time...", "press.undo_time")
        )
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._undo_time(), minutes)
        menu_bar.Append(edit_menu, "&Edit")

        wordpress_menu = wx.Menu()
        wp_rows = (
            ("&Connect a Site...", self._wordpress_commands.cmd_connect),
            ("&Switch Site...", self._wordpress_commands.cmd_switch_site),
            ("&Media Library...", self._wordpress_commands.cmd_media_library),
            ("Properties...", self._wordpress_commands.cmd_properties),
            ("Previous &Versions...", self._wordpress_commands.cmd_versions),
        )
        for label, handler in wp_rows:
            item = wordpress_menu.Append(wx.ID_ANY, label)
            self.frame.Bind(wx.EVT_MENU, lambda _e, fn=handler: fn(), item)
        for command_id, title, handler in (
            (
                "wordpress.open_by_address",
                "Open by &Web Address...",
                self._wordpress_commands.cmd_open_by_address,
            ),
            ("wordpress.trash", "Move to T&rash...", self._wordpress_commands.cmd_trash),
            ("wordpress.check", "Chec&k Before Publishing...", self._wordpress_commands.cmd_check),
            ("wordpress.copy_address", "Cop&y Address", self._wordpress_commands.cmd_copy_address),
            ("wordpress.open_on_site", "Open on S&ite", self._wordpress_commands.cmd_open_on_site),
        ):
            item = wordpress_menu.Append(wx.ID_ANY, self._menu_label(title, command_id))
            self.frame.Bind(wx.EVT_MENU, lambda _e, fn=handler: fn(), item)
        for command_id, title, option in (
            ("press.preflight", "Check &Automatically Before Publishing", "press_preflight"),
            ("press.copy_link", "Copy &Link After Publishing", "press_copy_link"),
        ):
            item = wordpress_menu.AppendCheckItem(wx.ID_ANY, self._menu_label(title, command_id))
            item.Check(getattr(self._host, option))
            self.frame.Bind(
                wx.EVT_MENU,
                lambda event, name=option: setattr(self._host, name, event.IsChecked()),
                item,
            )
        for command_id, label, action in workflow_commands(self._wordpress_commands):
            item = wordpress_menu.Append(wx.ID_ANY, self._menu_label(label, command_id))
            self.frame.Bind(wx.EVT_MENU, lambda _e, fn=action: fn(), item)
        menu_bar.Append(wordpress_menu, "&WordPress")

        forms_menu = wx.Menu()
        for label, handler in (
            ("&New Form...", self._forms_commands.cmd_new_form),
            ("&Check This Form...", self._forms_commands.cmd_check),
            ("&Fill It In Yourself...", self._forms_commands.cmd_fill_in),
            ("Form &Properties...", self._forms_commands.cmd_properties),
        ):
            item = forms_menu.Append(wx.ID_ANY, label)
            self.frame.Bind(wx.EVT_MENU, lambda _e, fn=handler: fn(), item)
        menu_bar.Append(forms_menu, "F&orms")

        view_menu = wx.Menu()
        palette = view_menu.Append(wx.ID_ANY, "Command &Palette...\tCtrl+Shift+P")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.open_palette(), palette)
        menu_bar.Append(view_menu, "&View")

        ai_menu = wx.Menu()
        ask = ai_menu.Append(wx.ID_ANY, "Ask About This &Document...\tCtrl+Alt+Z")
        choose = ai_menu.Append(wx.ID_ANY, "Choose Your &AI...\tCtrl+4")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.cmd_ai_ask_document(), ask)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.cmd_ai_choose(), choose)
        menu_bar.Append(ai_menu, "&AI")

        help_menu = wx.Menu()
        guide = help_menu.Append(wx.ID_ANY, "QuillPress &Guide\tCtrl+F1")
        about = help_menu.Append(wx.ID_ABOUT, "&About...\tAlt+F1")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.open_guide(), guide)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.show_about(), about)
        # The family's messages for this app (qv.md, Q-N2).
        from quill.ui.family_news import FAMILY_NEWS_LABEL, open_family_news

        news = help_menu.Insert(1, wx.ID_ANY, FAMILY_NEWS_LABEL)
        self.frame.Bind(wx.EVT_MENU, lambda _e: open_family_news(self, app_key="quillpress"), news)
        from quill.ui.whats_new import insert_whats_new_rows

        insert_whats_new_rows(self, help_menu, 2, "quillpress", _TITLE)  # and Changelog
        menu_bar.Append(help_menu, "&Help")

        from quill.ui.menu_lifetime import replace_menu_bar

        replace_menu_bar(self.frame, menu_bar)  # and destroy the old bar

    def _open_document(self) -> None:
        if self.control.IsModified():
            self._announce("Save your current edits before opening a document as a page.")
            return
        wordpress_press_word.open_document(self._wordpress_commands)

    def _undo(self) -> None:
        if wordpress_press_word.undo_document(self._wordpress_commands):
            return
        if self._wordpress_commands.can_undo_publish():
            self._wordpress_commands.cmd_undo_publish()
        elif self.control.CanUndo():
            self.control.Undo()
        else:
            self._announce("Nothing to undo here, so check Previous Versions.")

    def _undo_time(self) -> None:
        from quill.ui.wordpress_dialogs import ask_choice

        times = [0, 1, 5, 10, 15]
        index = ask_choice(
            self.frame,
            self._host.show_modal,
            title="Undo Publish Time",
            prompt="&Time for Undo Publish in this window:",
            rows=["Off", "1 minute", "5 minutes (default)", "10 minutes", "15 minutes"],
            initial=times.index(self._host.press_undo_minutes),
            help_text="After this time Ctrl+Z undoes typing. Off always leaves Ctrl+Z for text.",
        )
        if index is not None:
            self._host.press_undo_minutes = times[index]

    def _register_commands(self) -> None:
        for key, label, action in workflow_commands(self._wordpress_commands):
            self.commands.try_register(
                key, label.replace("&", ""), action, feature_id="core.wordpress"
            )
        for command_id, title, handler in (
            ("press.document", "Open Document as Page", self._open_document),
            ("wordpress.workbench", "Open WordPress Workbench", self.open_workbench),
            ("wordpress.connect", "Connect a WordPress Site", self._wordpress_commands.cmd_connect),
            ("wordpress.new_post", "New WordPress Post", self._wordpress_commands.cmd_new_post),
            ("wordpress.open", "Open WordPress Page or Post", self._wordpress_commands.cmd_open),
            (
                "wordpress.publish",
                "Publish or Update WordPress Page",
                self._wordpress_commands.cmd_publish,
            ),
            (
                "wordpress.media",
                "Open WordPress Media Library",
                self._wordpress_commands.cmd_media_library,
            ),
            (
                "wordpress.open_by_address",
                "Open by Web Address",
                self._wordpress_commands.cmd_open_by_address,
            ),
            ("wordpress.trash", "Move to Trash", self._wordpress_commands.cmd_trash),
            ("wordpress.check", "Check Before Publishing", self._wordpress_commands.cmd_check),
            ("wordpress.copy_address", "Copy Address", self._wordpress_commands.cmd_copy_address),
            ("wordpress.open_on_site", "Open on Site", self._wordpress_commands.cmd_open_on_site),
            ("forms.new", "New Form", self._forms_commands.cmd_new_form),
            ("forms.check", "Check This Form", self._forms_commands.cmd_check),
            ("press.palette", "Command Palette", self.open_palette),
            ("press.save_as", "Save Local As", self.save_as),
            ("quillpress.family_backup", "Back Up Family Settings", self.back_up_family_settings),
            (
                "quillpress.family_restore",
                "Restore Family Settings",
                self.restore_family_settings,
            ),
        ):
            self.commands.try_register(command_id, title, handler, feature_id="core.wordpress")

    def open_palette(self) -> None:
        dialog = CommandPaletteDialog(
            self.frame,
            self.commands,
            feature_manager=self.features,
            announce_fn=self._announce,
            binding_for=self._binding_for,
        )
        dialog.dialog.ShowModal()

    def open_workbench(self) -> None:
        open_workbench(
            self._wordpress_commands,
            announce=self._announce,
            safe_mode=bool(self._safe_mode),
            data_dir=app_data_dir(),
        )

    def open_local_path(self, path: Path) -> None:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            self._show_message_box(str(exc), "Open")
            return
        self.control.SetValue(text)
        self.control.SetInsertionPoint(0)
        self.path = path
        self._set_status(f"Opened {path.name}")

    def save_local(self) -> bool:
        if self.path is None:
            return self.save_as()
        try:
            self.path.write_text(self.control.GetValue(), encoding="utf-8")
            self.control.DiscardEdits()
            self._set_status(f"Saved {self.path.name}")
            return True
        except OSError as exc:
            self._show_message_box(str(exc), "Save")
            return False

    def save_as(self) -> bool:
        dialog = wx.FileDialog(
            self.frame,
            message="Save As",
            wildcard=(
                "Markdown (*.md)|*.md|HTML (*.html)|*.html|Text (*.txt)|*.txt|All files (*.*)|*.*"
            ),
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        )
        if dialog.ShowModal() != wx.ID_OK:
            dialog.Destroy()
            return False
        path = Path(dialog.GetPath())
        dialog.Destroy()
        self.path = path
        return self.save_local()

    def open_guide(self) -> None:
        webbrowser.open("https://community-access.github.io/quill/docs/wordpress-forms-guide.html")

    def open_in_browser(self, url: str) -> None:
        from quill.ui.wordpress_host import open_checked

        open_checked(url, self._announce, webbrowser.open)

    def show_about(self) -> None:
        from quill.core.app_version import describe_version
        from quill.ui.about_notices import show_app_about

        show_app_about(
            self,
            f"QuillPress\nVersion {describe_version(_VERSION, build=_BUILD)}",
            app="quillpress",
            app_name="QuillPress",
        )

    def exit_app(self) -> None:
        self.frame.Close(force=True)

    def _ai_control(self) -> wx.TextCtrl:
        return self.control

    def _ai_switch_route(self) -> str:
        return "AI menu, Choose Your AI"


def main() -> int:
    from quill.core.data_location import apply_pending_at_launch

    apply_pending_at_launch()
    from quill.core.ipc import release_primary_instance, try_claim_primary_instance
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness
    from quill.stability.safe_mode import should_enable_safe_mode

    safe_mode = should_enable_safe_mode(sys.argv[1:], os.environ)
    if not try_claim_primary_instance(slot=_IPC_SLOT):
        return 0
    enable_dpi_awareness()
    app = wx.App()
    frame = QuillPressFrame(safe_mode=safe_mode)
    frame.frame.Show()
    frame.frame.Raise()
    wx.CallAfter(start_home, frame._wordpress_commands)
    try:
        app.MainLoop()
    finally:
        release_primary_instance(slot=_IPC_SLOT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
