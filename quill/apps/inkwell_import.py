"""Abbreviations > Import Abbreviations... and Undo Last Import, in Quill Inkwell.

The same importers as Manage Abbreviations' Import button
(:mod:`quill.ui.abbreviation_import_dialog`): choose a source, preview, apply;
and the most recent import taken back in one step, even after a restart.
Undo Last Import is dimmed while the menu is open when there is no import
to take back, and its key still says so when pressed anyway
(:mod:`quill.apps.inkwell_list`).

They were File-menu rows until IW-BAK-2 (2026-12-28) left File holding only
Back Up, Restore and Exit. Importing abbreviations is an abbreviation command,
so the two rows sit in the Abbreviations menu, after New from Clipboard, on
the same keys (Ctrl+O and Ctrl+Shift+Z).
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["IMPORT_STATEFUL", "InkwellImportMixin"]

#: attribute name of a menu id -> the test that says whether it can act.
IMPORT_STATEFUL: tuple[tuple[str, str], ...] = (("_undo_import_id", "_has_last_import"),)


class InkwellImportMixin:
    """On ``QuillInkwellFrame``: the Abbreviations menu's import rows."""

    frame: Any

    def _append_import_rows(self, menu: Any) -> None:
        """A separator, then the two rows, at the end of *menu* (Abbreviations)."""
        import_id, undo_id = wx.NewIdRef(), wx.NewIdRef()
        self._import_id, self._undo_import_id = import_id, undo_id
        menu.AppendSeparator()
        menu.Append(import_id, "&Import Abbreviations...\tCtrl+O")
        menu.Append(undo_id, "U&ndo Last Import\tCtrl+Shift+Z")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.import_abbreviations(), id=import_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.undo_last_import(), id=undo_id)
        self._keep_menu_ids(import_id, undo_id)  # type: ignore[attr-defined]

    def _has_last_import(self) -> bool:
        from quill.core.expansion.importers.last_import import load_last_import

        try:
            return load_last_import() is not None
        except Exception:  # noqa: BLE001 - an unreadable record is no import to undo
            return False

    def _save_after_import(self) -> bool:
        from quill.core.abbreviations import save_abbreviation_library

        self._library.abbreviations.sort(key=lambda a: a.abbreviation.lower())  # type: ignore[attr-defined]
        save_abbreviation_library(self._library, self._data_dir)  # type: ignore[attr-defined]
        return True

    def _after_import(self) -> None:
        self._library_stamp = None
        self._reload_list()  # type: ignore[attr-defined]

    def import_abbreviations(self) -> None:
        """Abbreviations > Import Abbreviations...: every importer, previewed before it applies."""
        from quill.ui.abbreviation_import_dialog import run_import

        run_import(
            self.frame,
            self._library,  # type: ignore[attr-defined]
            self,
            save=self._save_after_import,
            on_changed=self._after_import,
        )

    def undo_last_import(self) -> None:
        """Abbreviations > Undo Last Import: the most recent import, taken back after a question."""
        from quill.ui.abbreviation_import_dialog import undo_last_import

        undo_last_import(
            self.frame,
            self._library,  # type: ignore[attr-defined]
            self,
            save=self._save_after_import,
            on_changed=self._after_import,
        )
