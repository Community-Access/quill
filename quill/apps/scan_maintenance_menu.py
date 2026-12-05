"""QUILL Scan's Help, support, diagnostics and update surfaces."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

from quill.apps.scan_version import BUILD, VERSION

__all__ = ["ScanMaintenanceMenuMixin"]

_APP_NAME = "QUILL Scan"


class ScanMaintenanceMenuMixin:
    def _append_scan_help_menu(self, bar: Any, wx: Any) -> None:
        help_menu = wx.Menu()
        self._add_scan_command(  # type: ignore[attr-defined]
            help_menu,
            "help",
            "help.context",
            "Help for This Control",
            "Context &Help\tF1",
            self._show_context_help,  # type: ignore[attr-defined]
            "F1",
        )
        self._add_scan_command(  # type: ignore[attr-defined]
            help_menu,
            "guide",
            "help.user_guide",
            "Open User Guide",
            "Open User &Guide...\tCtrl+F1",
            lambda: self.open_doc("userguide"),  # type: ignore[attr-defined]
            "Ctrl+F1",
        )
        self._add_scan_command(  # type: ignore[attr-defined]
            help_menu,
            "keys",
            "help.keyboard_reference",
            "Keyboard Reference",
            "&Keyboard Reference...\tCtrl+Alt+K",
            lambda: self.open_doc("keyboard-reference"),  # type: ignore[attr-defined]
            "Ctrl+Alt+K",
        )
        self._add_scan_command(  # type: ignore[attr-defined]
            help_menu,
            "release_notes",
            "help.release_notes",
            "QUILL Scan Release Notes",
            "Release no&tes...\tShift+F1",
            lambda: self.open_doc("release-notes-1.0"),  # type: ignore[attr-defined]
            "Shift+F1",
        )
        self._add_scan_command(  # type: ignore[attr-defined]
            help_menu,
            "changes",
            "help.whats_new",
            "What's New",
            "What's &New...\tCtrl+Shift+F1",
            lambda: self.open_doc("CHANGELOG"),  # type: ignore[attr-defined]
            "Ctrl+Shift+F1",
        )
        help_menu.AppendSeparator()
        self._add_scan_command(  # type: ignore[attr-defined]
            help_menu,
            "support",
            "help.support",
            "Get Help from Support",
            "Get Help from &Support...\tCtrl+Alt+F2",
            self.get_help_from_support,
            "Ctrl+Alt+F2",
        )
        self._add_scan_command(  # type: ignore[attr-defined]
            help_menu,
            "diagnostics",
            "help.save_diagnostics",
            "Save Diagnostics Bundle",
            "Save &Diagnostics Bundle...\tCtrl+Alt+D",
            self.save_diagnostics_bundle,
            "Ctrl+Alt+D",
            self._not_busy_reason,  # type: ignore[attr-defined]
        )
        self._add_scan_command(  # type: ignore[attr-defined]
            help_menu,
            "updates",
            "help.check_updates",
            "Check for Updates",
            "Check for &Updates...\tCtrl+Alt+U",
            self.check_for_updates,
            "Ctrl+Alt+U",
            self._not_busy_reason,  # type: ignore[attr-defined]
        )
        help_menu.AppendSeparator()
        self._add_scan_command(  # type: ignore[attr-defined]
            help_menu,
            "about",
            "help.about",
            "About QUILL Scan",
            "&About QUILL Scan...\tAlt+F1",
            self.about,  # type: ignore[attr-defined]
            "Alt+F1",
        )
        bar.Append(help_menu, "&Help")

    def get_help_from_support(self) -> None:
        from quill.core.app_version import describe_version
        from quill.ui.support_dialog import open_support_message

        scanner = self.scanners.GetStringSelection() or "No scanner selected"  # type: ignore[attr-defined]
        open_support_message(
            self,
            source_app=_APP_NAME,
            app_version=describe_version(VERSION, build=BUILD),
            extra={
                "Selected scanner": scanner,
                "Pages in workspace": str(len(self.pages)),  # type: ignore[attr-defined]
                "OCR engine": self.ocr.engine,  # type: ignore[attr-defined]
                "PageScan version": "0.1.0",
            },
        )

    def save_diagnostics_bundle(self) -> None:
        import wx

        from quill.core.paths import app_data_dir
        from quill.ui.dialog_contract import show_modal_dialog

        with wx.FileDialog(
            self,
            "Save QUILL Scan diagnostics bundle",
            defaultFile="quill-scan-diagnostics.zip",
            wildcard="ZIP archives (*.zip)|*.zip",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as dialog:
            if show_modal_dialog(dialog, "Save Diagnostics") != wx.ID_OK:
                return
            target = Path(dialog.GetPath())

        self.busy = True  # type: ignore[attr-defined]
        self.say("Building the diagnostics bundle.")  # type: ignore[attr-defined]

        def build() -> Path:
            from quill.stability.crash_report import build_diagnostic_bundle

            log = app_data_dir() / "logs" / "quill.log"
            return build_diagnostic_bundle(
                logs_path=log if log.is_file() else None,
                safe_mode=os.environ.get("QUILL_SAFE_MODE") == "1" or "--safe-mode" in sys.argv,
                recent_commands=self._recent_scan_commands,  # type: ignore[attr-defined]
                wx_version=wx.version(),
                output_path=target,
            )

        def built(result: Any) -> None:
            if result.exception():
                self.finish("Could not save the diagnostics bundle. Check the destination.")  # type: ignore[attr-defined]
                return
            self.finish(f"Diagnostics bundle saved: {result.result().name}")  # type: ignore[attr-defined]

        self.worker(build, built)  # type: ignore[attr-defined]

    def check_for_updates(self) -> None:
        from quill.core.app_version import installed_version
        from quill.core.updater.check import evaluate
        from quill.core.updates import fetch_app_releases, is_newer_version

        self.busy = True  # type: ignore[attr-defined]
        self.say("Checking for QUILL Scan updates.")  # type: ignore[attr-defined]
        current = installed_version(VERSION, build=BUILD)

        def fetch() -> object:
            return fetch_app_releases(
                "QuillScan",
                prefer_portable=self._scan_is_portable(),
                match_edition=False,
            )

        def checked(result: Any) -> None:
            if result.exception():
                self.finish("Could not check for updates. Check your connection and try again.")  # type: ignore[attr-defined]
                return
            releases = result.result()
            check = evaluate("quillscan", current, releases)
            target = check.target
            if not releases:
                self.finish("No newer published QUILL Scan package is available.")  # type: ignore[attr-defined]
                return
            if target is None or not is_newer_version(current, target.version):
                self.finish("Update check complete. This 1.0 build is up to date.")  # type: ignore[attr-defined]
                return
            self.finish(f"QUILL Scan {target.version} is available.")  # type: ignore[attr-defined]
            from quill.ui.dialog_contract import show_modal_dialog
            from quill.ui.update_notice import show_update_available

            choice = show_update_available(
                self.frame,  # type: ignore[attr-defined]
                app_name=_APP_NAME,
                current_version=current,
                release=target,
                show_modal_dialog=show_modal_dialog,
                announce=self._announce,  # type: ignore[attr-defined]
            )
            if choice == "update":
                import wx

                if not wx.LaunchDefaultBrowser(target.download_url):
                    self.say("The download page could not be opened. Try again from your browser.")  # type: ignore[attr-defined]

        self.worker(fetch, checked)  # type: ignore[attr-defined]

    @staticmethod
    def _scan_is_portable() -> bool:
        try:
            from quill.core.install_edition import PORTABLE, detect

            return detect() == PORTABLE
        except Exception:  # noqa: BLE001 - update preference must not block the check
            return False
