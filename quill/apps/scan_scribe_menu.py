"""Scribe for Documents menu and document bridge for QUILL Scan."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.ui.scribe_app_host import AppScribeMixin

__all__ = ["ScanScribeMenuMixin"]


class ScanScribeMenuMixin(AppScribeMixin):
    scribe_app_name = "QUILL Scan"

    def _append_scan_scribe_menu(self, file_menu: Any, wx: Any) -> None:
        scribe_menu = wx.Menu()
        for key, command_id, title, label, handler in (
            (
                "scribe_file",
                "scribe.convert_file",
                "Scribe: Convert a File",
                "Convert a &File...",
                self.scribe_convert_file,
            ),
            (
                "scribe_page",
                "scribe.convert_this",
                "Scribe: Convert This Scan Page",
                "Convert &This Scan Page...",
                self.scribe_convert_this,
            ),
            (
                "scribe_export",
                "scribe.export",
                "Scribe: Export This Scan Page",
                "&Export This Scan Page with Scribe...",
                self.scribe_export,
            ),
            (
                "scribe_link",
                "scribe.convert_link",
                "Scribe: Convert from a Link",
                "Convert from a &Link...",
                self.scribe_convert_link,
            ),
        ):
            self._add_scan_command(  # type: ignore[attr-defined]
                scribe_menu,
                key,
                command_id,
                title,
                label,
                handler,
                probe=self._page_reason  # type: ignore[attr-defined]
                if key in {"scribe_page", "scribe_export"}
                else None,
            )
        scribe_menu.AppendSeparator()
        for key, command_id, title, label, handler in (
            (
                "scribe_documents",
                "scribe.my_documents",
                "Scribe: Documents in My Account",
                "Documents in &My Scribe Account...",
                self.scribe_my_documents,
            ),
            (
                "scribe_conversions",
                "scribe.conversions",
                "Scribe: Conversions on This Computer",
                "&Conversions on This Computer...",
                self.scribe_conversions,
            ),
            (
                "scribe_status",
                "scribe.status",
                "Scribe Status",
                "Scribe &Status",
                self.scribe_status,
            ),
            (
                "scribe_repeat",
                "scribe.repeat",
                "Repeat Last Scribe Message",
                "&Repeat Last Scribe Message",
                self.scribe_repeat,
            ),
        ):
            self._add_scan_command(  # type: ignore[attr-defined]
                scribe_menu, key, command_id, title, label, handler
            )
        scribe_menu.AppendSeparator()
        for key, command_id, title, label, handler in (
            (
                "scribe_sign_in",
                "scribe.sign_in",
                "Scribe: Sign In",
                "Sign &In...",
                self.scribe_sign_in,
            ),
            (
                "scribe_sign_out",
                "scribe.sign_out",
                "Scribe: Sign Out",
                "Sign &Out",
                self.scribe_sign_out,
            ),
            (
                "scribe_account",
                "scribe.account",
                "Scribe: Open My Account in Browser",
                "Open My Scribe &Account in Browser",
                self.scribe_account,
            ),
            (
                "scribe_options",
                "scribe.options",
                "Scribe Options",
                "O&ptions...",
                self.scribe_options,
            ),
            (
                "scribe_about",
                "scribe.about",
                "About Scribe for Documents",
                "A&bout Scribe for Documents",
                self.scribe_about,
            ),
        ):
            self._add_scan_command(  # type: ignore[attr-defined]
                scribe_menu, key, command_id, title, label, handler
            )
        file_menu.AppendSubMenu(scribe_menu, "Scri&be for Documents")
        self._scribe_menu_ready()

    def _scribe_frame(self) -> Any:
        return self.frame  # type: ignore[attr-defined]

    def _scribe_document(self) -> tuple[Path | None, bool, str] | None:
        current = self.current  # type: ignore[attr-defined]
        if current is None or not current.image.is_file():
            return None
        return current.image, False, str(self.editor.GetValue())  # type: ignore[attr-defined]

    def _scribe_save_document(self) -> None:
        return None
