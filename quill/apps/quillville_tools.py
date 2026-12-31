"""Family tools and options (``quillville-hub.md`` section 10, and the Options menu).

* **Back Up Family Settings** writes one zip of every app's settings, on the
  task manager, and says what went in -- and that passwords and keys did not.
* **Restore Family Settings** names the apps a backup would change, refuses
  while any of them is open, asks, and only then writes.
* **Check the Family** is a plain read-only report with Copy, for support.
* **Open the Data Folder** opens it in File Explorer.
* **Emergency Removal** is :mod:`quill.apps.quillville_removal`; Check the
  Family's intro points there, for when you want everything gone.

The report window (:class:`TextReportDialog`) is shared with Update Notes
for This App and the Update question: a multi-line plain EDIT box filled
after it is made (a long text given to the constructor makes wx build
RichEdit, which JAWS shows blank in braille), with Copy and Close, run
through the shell's modal path.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import wx

from quill.ui.dialog_contract import apply_modal_ids, bind_close_button
from quill.ui.dpi import dip, dip_size

__all__ = ["QuillVilleToolsMixin", "TextReportDialog"]

_BACKUP_TITLE = "Back Up Family Settings"
_RESTORE_TITLE = "Restore Family Settings"
_FAMILY_TITLE = "Check the Family"


class TextReportDialog(wx.Dialog):
    """A report to read with the arrow keys, with Copy and Close.

    With *confirm_label* it is a question instead (Update Quill Weather, with
    what the update changes): that button is the default, and Cancel replaces
    Close. Neither Close nor Cancel carries an access key (GATE-14).
    """

    def __init__(
        self,
        parent: Any,
        *,
        title: str,
        intro: str,
        text: str,
        box_name: str,
        copy: Any,
        box_help: str = "",
        confirm_label: str = "",
    ) -> None:
        super().__init__(
            parent,
            title=title,
            size=dip_size(parent, 640, 480),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.text = text
        self._copy = copy
        gap = dip(self, 10)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label=intro), 0, wx.ALL, gap)
        self.box = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP)
        self.box.SetName(box_name)
        self.box.SetHelpText(
            box_help
            or "The whole report, to read with the arrow keys. Copy puts all of it on "
            "the clipboard."
        )
        self.box.ChangeValue(text)
        self.box.SetInsertionPoint(0)
        root.Add(self.box, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.AddStretchSpacer()
        copy_button = wx.Button(self, wx.ID_ANY, "&Copy")
        copy_button.SetHelpText("Copy the whole report to the clipboard.")
        copy_button.Bind(wx.EVT_BUTTON, lambda _e: self._copy(self.text))
        row.Add(copy_button, 0, wx.RIGHT, dip(self, 6))
        close_label = "Cancel" if confirm_label else "Close"
        if confirm_label:
            confirm = wx.Button(self, wx.ID_OK, confirm_label)
            confirm.SetHelpText(f"{confirm_label.replace('&', '')} now. Enter does the same.")
            confirm.SetDefault()
            row.Add(confirm, 0, wx.RIGHT, dip(self, 6))
        close_button = wx.Button(self, wx.ID_CANCEL, close_label)
        close_button.SetHelpText(
            "Close this window and change nothing. Escape does the same."
            if confirm_label
            else "Close this window. Escape does the same."
        )
        bind_close_button(self, close_button, modeless=False)
        row.Add(close_button, 0)
        root.Add(row, 0, wx.EXPAND | wx.ALL, gap)
        self.SetSizer(root)
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK if confirm_label else wx.ID_CANCEL,
            affirmative_label=confirm_label or "Close",
            cancel_id=wx.ID_CANCEL,
            cancel_label=close_label,
        )
        self.box.SetFocus()


class QuillVilleToolsMixin:
    """The Tools and Options menus. Mixed into ``QuillVilleFrame``."""

    # -- the report window --------------------------------------------------------- #

    def show_text_report(
        self,
        title: str,
        intro: str,
        text: str,
        *,
        box_name: str,
        box_help: str = "",
        confirm_label: str = "",
    ) -> bool:
        """Show a report (or, with *confirm_label*, a question); True only for its answer."""

        def copy(value: str) -> None:
            if self._copy_to_clipboard(value):  # type: ignore[attr-defined]
                self._announce("Copied.")  # type: ignore[attr-defined]
            else:
                self._announce("Could not open the clipboard.")  # type: ignore[attr-defined]

        dialog = TextReportDialog(
            self._dialog_parent(),  # type: ignore[attr-defined]
            title=title,
            intro=intro,
            text=text,
            box_name=box_name,
            copy=copy,
            box_help=box_help,
            confirm_label=confirm_label,
        )
        try:
            answer = self._show_modal_dialog(dialog, title)  # type: ignore[attr-defined]
            return bool(confirm_label) and answer == wx.ID_OK
        finally:
            dialog.Destroy()

    # -- Check the Family ------------------------------------------------------------- #

    def family_report(self) -> str:
        from quill.core.quillville.builtin import current_quillville_version
        from quill.core.quillville.health import health_report

        apps = [row.app for row in self._rows]  # type: ignore[attr-defined]
        return health_report(
            apps,
            self._locals,  # type: ignore[attr-defined]
            quillville_version=current_quillville_version(),
            generated_at=self._services.now().isoformat(timespec="seconds"),  # type: ignore[attr-defined]
        )

    def cmd_check_family(self) -> None:
        """Tools > Check the Family: a report to read and copy for support."""
        self.show_text_report(
            _FAMILY_TITLE,
            "Each installed QUILL app: its program, its version and the shared runtime. "
            "To remove every QUILL product, or what an uninstall left behind, use "
            "Tools, Emergency Removal.",
            self.family_report(),
            box_name="Family report",
        )

    # -- backup and restore ------------------------------------------------------------- #

    def _choose_file(self, title: str, *, save: bool, default_name: str = "") -> Path | None:
        style = wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT if save else wx.FD_OPEN | wx.FD_FILE_MUST_EXIST
        dialog = wx.FileDialog(
            self._dialog_parent(),  # type: ignore[attr-defined]
            message=title,
            defaultFile=default_name,
            wildcard="Family settings backups (*.zip)|*.zip",
            style=style,
        )
        try:
            if self._show_modal_dialog(dialog, title) != wx.ID_OK:  # type: ignore[attr-defined]
                return None
            return Path(dialog.GetPath())
        finally:
            dialog.Destroy()

    def cmd_backup(self) -> None:
        """Tools > Back Up Family Settings."""
        stamp = self._services.now()  # type: ignore[attr-defined]
        target = self._choose_file(
            _BACKUP_TITLE,
            save=True,
            default_name=f"QUILL family settings {stamp.date().isoformat()}.zip",
        )
        if target is None:
            return
        if target.suffix.lower() != ".zip":
            target = target.with_name(target.name + ".zip")
        from quill.core.quillville.backup import backup_family_settings

        sources = self._services.backup_sources  # type: ignore[attr-defined]
        self._set_status("Backing up the family's settings...")  # type: ignore[attr-defined]

        def work(**_kw: Any) -> Any:
            return backup_family_settings(
                target, stamped=stamp.isoformat(timespec="seconds"), sources=sources
            )

        self._task_manager.submit(  # type: ignore[attr-defined]
            "quillville-backup",
            work,
            on_success=lambda _n, result: self._announce(result.message),  # type: ignore[attr-defined]
            on_failure=lambda _n, error: self._announce(  # type: ignore[attr-defined]
                f"The backup could not be written: {error}"
            ),
        )

    def cmd_restore(self) -> None:
        """Tools > Restore Family Settings: which apps, all closed, then asked."""
        source = self._choose_file(_RESTORE_TITLE, save=False)
        if source is None:
            return
        from quill.core.quillville.backup import describe_backup

        contents = describe_backup(source)
        if contents is None or not contents.apps:
            self._show_message_box(  # type: ignore[attr-defined]
                f"{source.name} is not a QuillVille family settings backup, or it holds no "
                "settings this QuillVille can restore.",
                _RESTORE_TITLE,
                wx.OK | wx.ICON_INFORMATION,
            )
            return
        names = [name for _key, name in contents.apps]
        keys = {key for key, _name in contents.apps}
        running = [
            row.app.name
            for row in self._rows  # type: ignore[attr-defined]
            # "family" is the settings every app shares (sounds, quiet hours,
            # speech): any open app writes those back when it closes.
            if (row.key in keys or "family" in keys) and row.local.running is True
        ]
        if running:
            self._show_message_box(  # type: ignore[attr-defined]
                f"Close {', '.join(running)} first, then restore. Settings written under an "
                "open app are overwritten when it closes.",
                _RESTORE_TITLE,
                wx.OK | wx.ICON_INFORMATION,
            )
            return
        from quill.core.quillville.backup import sign_in_sentence

        question = (
            f"This backup has the settings of {', '.join(names)}. Restoring replaces their "
            f"current settings with the backup's. {sign_in_sentence(contents.sign_in_again)} "
            "Restore now?"
        )
        if not self._ask(question, _RESTORE_TITLE):  # type: ignore[attr-defined]
            return
        from quill.core.quillville.backup import restore_family_settings

        sources = self._services.backup_sources  # type: ignore[attr-defined]

        def work(**_kw: Any) -> Any:
            return restore_family_settings(source, sources=sources, only_apps=keys)

        def done(_name: str, result: Any) -> None:
            from quill.core.quillville.settings import load_settings

            self._settings = load_settings(self._services.data_dir)  # type: ignore[attr-defined]
            self._announce(result.message)  # type: ignore[attr-defined]

        self._task_manager.submit(  # type: ignore[attr-defined]
            "quillville-restore",
            work,
            on_success=done,
            on_failure=lambda _n, error: self._announce(  # type: ignore[attr-defined]
                f"Nothing was restored: {error}"
            ),
        )

    # -- the data folder ----------------------------------------------------------------- #

    def cmd_open_data_folder(self) -> None:
        """Tools > Open the Data Folder, in File Explorer."""
        folder = self._services.data_dir  # type: ignore[attr-defined]
        try:
            if hasattr(os, "startfile"):
                os.startfile(str(folder))  # noqa: S606 - the family's own data folder
            else:
                from quill.core.file_manager import reveal_in_file_manager

                reveal_in_file_manager(folder)
        except OSError as error:
            self._announce(f"Could not open the data folder {folder}: {error}")  # type: ignore[attr-defined]

    # -- options ----------------------------------------------------------------------- #

    def _save_settings(self) -> bool:
        """Save; False when it failed (the shared write reporting has already said so)."""
        from quill.core.quillville.settings import save_settings
        from quill.core.reported_save import saved

        return bool(saved(lambda: save_settings(self._services.data_dir, self._settings)))  # type: ignore[attr-defined]

    def set_check_automatically(self, enabled: bool) -> None:
        """Options > Check for Updates Automatically."""
        self._settings.check_automatically = bool(enabled)  # type: ignore[attr-defined]
        self._save_settings()
        hours = self._settings.check_interval_hours  # type: ignore[attr-defined]
        self._announce(  # type: ignore[attr-defined]
            f"QuillVille will check for updates every {hours} hours."
            if enabled
            else "QuillVille will check for updates only when you refresh."
        )
        if enabled:
            self._background_check()  # type: ignore[attr-defined]

    def set_install_automatically(self, enabled: bool) -> None:
        """Options > Install Updates Automatically (for apps that are not running)."""
        self._settings.install_automatically = bool(enabled)  # type: ignore[attr-defined]
        self._save_settings()
        self._announce(  # type: ignore[attr-defined]
            "QuillVille will install updates by itself, for apps that are not open."
            if enabled
            else "QuillVille will ask before installing updates."
        )

    def show_setup_window_enabled(self) -> bool:
        """Options > Show Each Installer's Full Setup Window: the family's preference."""
        return bool(self._services.action_env.show_setup_window())  # type: ignore[attr-defined]

    def set_show_setup_window(self, enabled: bool) -> None:
        """Options > Show Each Installer's Full Setup Window (off: every setup runs quietly).

        One preference for the family (:mod:`quill.core.install_preferences`):
        each app's own Check for Updates follows it too.
        """
        from quill.core.install_preferences import set_show_setup_window

        try:
            set_show_setup_window(enabled)
        except OSError as error:
            self._announce(f"The setting could not be saved: {error}")  # type: ignore[attr-defined]
            return
        self._announce(  # type: ignore[attr-defined]
            "Each installer will show its full setup window, and come to the front."
            if enabled
            else "Each installer will run quietly, and QuillVille will say what it is doing."
        )

    def launch_at_startup_available(self) -> bool:
        try:
            from quill.platform.windows import quillville_startup

            return bool(quillville_startup.is_available())
        except Exception:  # noqa: BLE001
            return False

    def launch_at_startup_enabled(self) -> bool:
        try:
            from quill.platform.windows import quillville_startup

            return bool(quillville_startup.is_launch_at_startup_enabled())
        except Exception:  # noqa: BLE001
            return False

    def set_launch_at_startup(self, enabled: bool) -> None:
        """Options > Start QuillVille with Windows, in the notification area."""
        from quill.platform.windows import quillville_startup

        done = quillville_startup.set_launch_at_startup(enabled)
        menu_bar = self.frame.GetMenuBar()  # type: ignore[attr-defined]
        item_id = getattr(self, "_startup_item_id", None)
        if menu_bar is not None and item_id is not None:
            menu_bar.Check(int(item_id), self.launch_at_startup_enabled())
        if not done:
            self._announce("Windows did not allow the startup setting to change.")  # type: ignore[attr-defined]
            return
        self._announce(  # type: ignore[attr-defined]
            "QuillVille will start with Windows, in the notification area."
            if enabled
            else "QuillVille will not start with Windows."
        )
