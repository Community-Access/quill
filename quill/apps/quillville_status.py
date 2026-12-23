"""QuillVille's status bar: cells you reach with F6, and Read Status Bar.

The family's status bar, as in QUILL Lite, Quill Radio and Quill Weather: a row
of cells along the bottom of the window (:class:`quill.ui.workbench_status_bar.WorkbenchStatusBar`),
reached with **F6** and only F6, so Tab never detours through it; Left and
Right move across it, Enter does the cell's obvious thing, the Applications key
gives Copy and Help for This Cell, and Escape (or F6 again) goes back to where
you were. The same facts are mirrored into the native status bar, so a screen
reader's own read-status-bar key says them too.

The cells, left to right, each left out while it has nothing to say:

* **App** -- the selected app, its version here and its state ("Quill Weather
  3.2.0, update 3.2.1 available"); Enter goes to the app list.
* **Download** -- an install, update or repair in progress, with its percent.
* **Updates** -- how many are ready; Enter shows only those.
* **Installed** -- how many apps are on this computer; Enter shows only those.
* **Notifications** -- how many family messages are new; Enter opens the page.
* **Catalogue** -- when the app list was last checked; Enter checks it again.

**View > Read Status Bar** (Shift+F6, QUILL Player's key) says every cell in one
sentence without moving focus; **View > Status Bar** (Alt+Shift+B, QUILL's and
QUILL Lite's key) hides and shows it, remembered between runs.

GATE-13: a cell changing is never announced -- arriving on a cell reads it,
because each cell is a button named for what it says. Read Status Bar is the
one sentence of its own, because it is asked for.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.apps.quillville_model import app_cell, count_installed

__all__ = ["NATIVE_FIELDS", "QuillVilleStatusMixin"]

#: The native bar's fields: the last message (the shell's), then the cells.
NATIVE_FIELDS = 2


class QuillVilleStatusMixin:
    """The status row and its commands. Mixed into ``QuillVilleFrame``."""

    _status_row: Any = None

    # -- building -------------------------------------------------------------- #

    def _build_status_row(self, parent: Any) -> Any:
        """The row of cells, under the pages; returns its panel for the frame's sizer."""
        from quill.ui.workbench_status_bar import StatusCell, WorkbenchStatusBar

        frame = self.frame  # type: ignore[attr-defined]
        native = frame.GetStatusBar() or frame.CreateStatusBar()
        native.SetFieldsCount(NATIVE_FIELDS)
        native.SetStatusWidths([-2, -3])
        self._progress_notes: dict[str, str] = {}
        cells = (
            StatusCell(
                "app",
                "App",
                self.app_status_text,
                "The selected app, the version on this computer and whether an update is "
                "ready. Enter goes to the app list.",
                activate=lambda: self.show_page(0),  # type: ignore[attr-defined]
            ),
            StatusCell(
                "download",
                "Download",
                self.download_status_text,
                "An install, update or repair in progress, and how far it has got. It "
                "is shown only while one is running.",
            ),
            StatusCell(
                "updates",
                "Updates",
                self.updates_status_text,
                "How many of your apps have an update ready. Enter shows only those apps.",
                activate=lambda: self.set_filter("updates"),  # type: ignore[attr-defined]
            ),
            StatusCell(
                "installed",
                "Installed",
                self.installed_status_text,
                "How many QUILL apps are on this computer. Enter shows only those apps.",
                activate=lambda: self.set_filter("installed"),  # type: ignore[attr-defined]
            ),
            StatusCell(
                "notifications",
                "Notifications",
                self.notifications_status_text,
                "How many of the family's messages you have not read yet. Enter opens "
                "the Notifications page.",
                activate=lambda: self.show_notifications(),  # type: ignore[attr-defined]
            ),
            StatusCell(
                "catalogue",
                "Catalogue",
                self.catalogue_status_text,
                "When QuillVille last checked the list of apps and their releases. "
                "Enter checks again.",
                activate=lambda: self.cmd_refresh(),  # type: ignore[attr-defined]
            ),
        )
        self._status_row = WorkbenchStatusBar(
            frame,
            parent,
            cells,
            copy_text=self._copy_status_text,
            show_help=self._status_cell_help,
            native_field=1,
        )
        visible = bool(getattr(self._settings, "show_status_bar", True))  # type: ignore[attr-defined]
        self._status_row.panel.Show(visible)
        native.Show(visible)
        return self._status_row.panel

    # -- the cells' words ---------------------------------------------------------- #

    def app_status_text(self) -> str:
        return app_cell(self.selected_row())  # type: ignore[attr-defined]

    def download_status_text(self) -> str:
        """Each action in progress, with how far it has got; "" when none is."""
        notes = getattr(self, "_progress_notes", {})
        working: dict[str, str] = getattr(self, "_working", {})
        for key in [key for key in notes if key not in working]:
            notes.pop(key)  # finished: its last percent is not news
        names = {row.key: row.app.name for row in getattr(self, "_rows", [])}
        return "; ".join(
            notes.get(key) or f"{gerund.capitalize()} {names.get(key, key)}"
            for key, gerund in working.items()
        )

    def updates_status_text(self) -> str:
        if not getattr(self, "_releases_checked", False):
            return "not checked"
        ready = self.updates_ready()  # type: ignore[attr-defined]
        return f"{ready} ready" if ready else "none ready"

    def installed_status_text(self) -> str:
        count = count_installed(getattr(self, "_rows", []))
        if not count:
            return "none"
        return f"{count} {'app' if count == 1 else 'apps'}"

    def notifications_status_text(self) -> str:
        count = getattr(self, "_unseen_shown", None)
        if count is None:
            count = self._unseen_count()  # type: ignore[attr-defined]
        return f"{count} new" if count else "none new"

    def catalogue_status_text(self) -> str:
        text = self.last_checked_cell()  # type: ignore[attr-defined]
        return f"{text[:1].lower()}{text[1:]}" if text.startswith("Checked") else text

    # -- keeping it current ---------------------------------------------------------- #

    def _refresh_status_cells(self) -> None:
        """Repaint every cell from what is known now. Never announced (GATE-13)."""
        row = getattr(self, "_status_row", None)
        if row is None:
            return
        try:
            row.refresh()
        except RuntimeError:  # the window is being destroyed
            pass

    def _note_progress(self, key: str, text: str) -> None:
        """A worker's progress, on the UI thread: the Download cell follows."""
        notes = getattr(self, "_progress_notes", None)
        if notes is None:
            return
        notes[key] = text
        self._refresh_status_cells()

    # -- the commands ------------------------------------------------------------------ #

    def status_bar_text(self) -> str:
        """Every cell that has something to say, as one sentence."""
        row = getattr(self, "_status_row", None)
        if row is None:
            return ""
        spoken: list[str] = []
        for cell in row._cells:  # noqa: SLF001 - the cells this mixin made
            try:
                value = cell.text()
            except Exception:  # noqa: BLE001 - a cell never raises
                value = ""
            if value:
                spoken.append(f"{cell.name}, {value}")
        return ". ".join(spoken) + "." if spoken else ""

    def cmd_read_status_bar(self) -> None:
        """View > Read Status Bar: every cell, said once, focus left where it is."""
        self._announce(self.status_bar_text() or "The status bar is empty.")  # type: ignore[attr-defined]

    def cmd_toggle_status_bar(self) -> None:
        """View > Status Bar: hide or show the row, remembered."""
        settings = self._settings  # type: ignore[attr-defined]
        settings.show_status_bar = not settings.show_status_bar
        self._save_settings()  # type: ignore[attr-defined]
        self._apply_status_bar_visibility()
        item_id = getattr(self, "_status_bar_item_id", None)
        bar = self.frame.GetMenuBar()  # type: ignore[attr-defined]
        if item_id is not None and bar is not None:
            bar.Check(int(item_id), settings.show_status_bar)
        # An outcome on nothing that has focus: the reader would not say it.
        self._announce("Status bar shown." if settings.show_status_bar else "Status bar hidden.")  # type: ignore[attr-defined]

    def _apply_status_bar_visibility(self) -> None:
        row = getattr(self, "_status_row", None)
        if row is None:
            return
        visible = bool(self._settings.show_status_bar)  # type: ignore[attr-defined]
        if not visible and row.has_focus():
            row.leave()
        row.panel.Show(visible)
        frame = self.frame  # type: ignore[attr-defined]
        native = frame.GetStatusBar()
        if native is not None:
            native.Show(visible)
        if visible:
            self._refresh_status_cells()
        frame.Layout()
        frame.SendSizeEvent()

    def focus_status_bar(self) -> None:
        """F6: into the status bar, or back out to where you were."""
        row = getattr(self, "_status_row", None)
        if row is None or not row.panel.IsShown():
            return
        if row.has_focus():
            row.leave()
            return
        self._refresh_status_cells()
        row.enter(wx.Window.FindFocus())

    # -- a cell's menu ---------------------------------------------------------------- #

    def _copy_status_text(self, text: str) -> None:
        if self._copy_to_clipboard(text):  # type: ignore[attr-defined]
            self._announce("Copied.")  # type: ignore[attr-defined]
        else:
            self._announce("Could not open the clipboard.")  # type: ignore[attr-defined]

    def _status_cell_help(self, cell: Any) -> None:
        self._show_message_box(cell.help, f"Status bar help: {cell.name}")  # type: ignore[attr-defined]
