"""Clipboard > Clipman: work with Clipman when it is there (IW-CLIP-5, 15 to 17).

Clipman stays its own app (IW-CLIP-1). Everything here goes through
:class:`quill.platform.windows.clipman_bridge.ClipmanBridge` -- Clipman's own
command line, the clipboard, and its export -- and nothing ever writes
Clipman's history file (IW-CLIP-2):

* **Open Clipman History** -- ``clipman.exe --show``; needs Clipman running.
* **Send the Clipboard to Clipman** -- the clipboard's text as a file Clipman
  imports, deleted afterwards; the history window sends an entry, or the
  marked ones at once (``--import``).
* **Import from Clipman** -- a fresh ``--export`` snapshot, read and deleted.
  A history protected by Clipman's password asks for it once and forgets it.
* **Clipman's entries in the history window** (IW-CLIP-17) -- the same
  snapshot, made off the UI thread when the window opens and on F5, shown
  beside Inkwell's entries and stored nowhere. Only when Clipman is on this
  computer (:meth:`InkwellClipmanMixin._clipman_view_wanted`).
* **Use Copied Clipman Entries** -- entries copied inside Clipman arrive on
  the clipboard in Clipman's own format; Inkwell offers to make them
  abbreviations or add them to its history, names and groups kept.
* **Pause Clipman While Inkwell Expands or Pastes** -- ``--pause`` before a
  paste Inkwell makes and ``--resume`` after it, when chosen.

Every Clipman run happens off the UI thread; each says one sentence. When
Clipman is not installed the rows are dimmed while the menu is open and their
keys say "Clipman was not found on this computer."
"""

from __future__ import annotations

import contextlib
import json
import logging
from collections.abc import Iterator
from typing import Any

import wx

logger = logging.getLogger(__name__)

__all__ = ["InkwellClipmanMixin", "clipman_document"]


def _window_alive(window: Any) -> bool:
    """Whether *window* is still open: a snapshot may come back after it closed."""
    try:
        return bool(window) and not window.IsBeingDeleted()
    except RuntimeError:  # the wx object is already gone
        return False


def clipman_document(entries: list[Any]) -> bytes:
    """Copied Clipman entries in Clipman's own export shape, for its importer."""
    rows = [
        {
            "Id": entry.entry_id,
            "Text": entry.text,
            "Name": entry.name,
            "Group": entry.group,
            "Pinned": entry.pinned,
            "IsTemplate": entry.is_template,
        }
        for entry in entries
    ]
    return json.dumps({"Version": 1, "Entries": rows}).encode("utf-8")


class InkwellClipmanMixin:
    """On ``QuillInkwellFrame``: the Clipman submenu's commands."""

    frame: Any
    _clip_service: Any
    _clipman_seen: tuple[str, ...] = ()

    # -- finding Clipman ---------------------------------------------------- #

    def _clipman_bridge(self) -> Any:
        from quill.platform.windows.clipman_bridge import ClipmanBridge

        service = self._clip_service
        path = service.config.clipman_path if service is not None else ""
        return ClipmanBridge(configured_path=path)

    def _clipman_status(self) -> Any:
        """Where Clipman is and whether it runs; "not installed" when unknown."""
        from quill.platform.windows.clipman_bridge import ClipmanStatus

        try:
            return self._clipman_bridge().locate()
        except Exception:  # noqa: BLE001 - not Windows, or nothing readable
            return ClipmanStatus(None, False)

    def _clipman_facts(self) -> dict[str, bool]:
        status = self._clipman_status()
        return {"clipman_installed": status.installed, "clipman_running": status.running}

    def _run_clipman(self, name: str, work: Any, after: Any = None) -> None:
        """Run *work* off the UI thread; say what it returned (or pass it to *after*)."""

        def done(_operation: str, result: object) -> None:
            if after is not None:
                after(result)
            elif result:
                self._announce(str(result))  # type: ignore[attr-defined]

        def failed(_operation: str, error: BaseException) -> None:
            message = getattr(error, "user_message", None)
            said = message() if callable(message) else "Clipman did not answer."
            self._announce(f"{said} Nothing was changed.")  # type: ignore[attr-defined]

        # The manager passes its own keyword arguments; the work takes none.
        self._task_manager.submit(name, lambda **_kw: work(), on_success=done, on_failure=failed)  # type: ignore[attr-defined]

    # -- the commands -------------------------------------------------------- #

    def open_clipman_history(self) -> None:
        service = self._clipboard_or_say("clipman_show", **self._clipman_facts())  # type: ignore[attr-defined]
        if service is not None:
            bridge = self._clipman_bridge()
            self._run_clipman("inkwell-clipman-show", lambda: bridge.signal("--show"))

    def send_clipboard_to_clipman(self) -> None:
        service = self._clipboard_or_say("clipman_send", **self._clipman_facts())  # type: ignore[attr-defined]
        if service is None:
            return
        text = self._clipboard_text()  # type: ignore[attr-defined]
        if not text:
            self._announce("The clipboard has no text to send to Clipman.")  # type: ignore[attr-defined]
            return
        self.send_text_to_clipman(text)

    def send_text_to_clipman(self, text: str) -> None:
        bridge = self._clipman_bridge()
        self._run_clipman("inkwell-clipman-send", lambda: bridge.send_text(text, via="file"))

    def send_entries_to_clipman(self, rows: list[tuple[str, str]]) -> None:
        bridge = self._clipman_bridge()
        self._run_clipman("inkwell-clipman-send-many", lambda: bridge.send_entries(rows))

    def import_from_clipman(self, password: str | None = None) -> None:
        """A snapshot of Clipman's history, into Inkwell's (which must be on)."""
        service = self._clipboard_or_say("clipman_import", **self._clipman_facts())  # type: ignore[attr-defined]
        if service is None:
            return
        if not service.config.enabled:
            self._announce(service.import_clipman([]))  # type: ignore[attr-defined]
            return
        bridge = self._clipman_bridge()

        def work() -> object:
            from quill.core.clipboard_history.clipman import ClipmanPasswordRequiredError

            try:
                return bridge.export_snapshot(password=password)
            except ClipmanPasswordRequiredError as problem:
                return problem

        def after(result: object) -> None:
            from quill.core.clipboard_history.clipman import ClipmanPasswordRequiredError

            if isinstance(result, ClipmanPasswordRequiredError):
                if password is not None:
                    self._announce("That is not Clipman's history password. Nothing was imported.")  # type: ignore[attr-defined]
                    return
                asked = self._ask_clipman_password()
                if asked:
                    self.import_from_clipman(asked)
                return
            self._announce(service.import_clipman(list(result or [])))  # type: ignore[attr-defined, call-overload]
            window = getattr(self, "_clip_window", None)
            if window is not None:
                window.refresh()

        self._run_clipman("inkwell-clipman-import", work, after)

    # -- Clipman's entries beside Inkwell's (IW-CLIP-17) -------------------- #

    def _clipman_view_wanted(self) -> bool:
        """Whether the history window shows Clipman's entries: only when Clipman is here."""
        return self._clip_service is not None and bool(self._clipman_status().installed)

    def fetch_clipman_view(
        self, window: Any, *, password: str | None = None, announce: bool = False
    ) -> None:
        """A fresh snapshot for *window*, off the UI thread; it shows what comes back."""
        bridge = self._clipman_bridge()

        def work(**_kw: Any) -> object:
            from quill.core.clipboard_history.clipman import ClipmanPasswordRequiredError

            try:
                return bridge.export_snapshot(password=password)
            except ClipmanPasswordRequiredError as problem:
                return problem

        def done(_operation: str, result: object) -> None:
            if _window_alive(window):
                window.show_clipman(result, announce=announce)

        def failed(_operation: str, error: BaseException) -> None:
            message = getattr(error, "user_message", None)
            said = message() if callable(message) else "Clipman did not answer."
            if _window_alive(window):
                window.clipman_failed(f"{said} Clipman's entries are not shown.", announce=announce)

        self._task_manager.submit(  # type: ignore[attr-defined]
            "inkwell-clipman-view", work, on_success=done, on_failure=failed
        )

    def _ask_clipman_password(self, message: str = "") -> str:
        dialog = wx.PasswordEntryDialog(
            self.frame,
            message
            or "Clipman keeps its history behind a password. Type it to import the "
            "history; Inkwell uses it once and does not keep it.",
            "Clipman Password",
        )
        try:
            if self._show_modal_dialog(dialog, "Clipman Password") != wx.ID_OK:  # type: ignore[attr-defined]
                return ""
            return str(dialog.GetValue())
        finally:
            dialog.Destroy()

    def toggle_pause_clipman(self) -> None:
        service = self._clipboard_or_say("clipman_pause", **self._clipman_facts())  # type: ignore[attr-defined]
        if service is None:
            self._sync_clipboard_checks()  # type: ignore[attr-defined]
            return
        on = not service.config.pause_clipman
        service.update_config(service.config.with_changes(pause_clipman=on))
        self._sync_clipboard_checks()  # type: ignore[attr-defined]
        self._announce(  # type: ignore[attr-defined]
            "Clipman is paused while Inkwell pastes, and resumed after."
            if on
            else "Clipman keeps recording while Inkwell pastes."
        )

    @contextlib.contextmanager
    def _clipman_paused(self) -> Iterator[None]:
        """Pause Clipman around a paste, when chosen and Clipman is running."""
        service = self._clip_service
        bridge = None
        if service is not None and service.config.pause_clipman:
            bridge = self._clipman_bridge()
            if not self._clipman_status().running:
                bridge = None
        if bridge is not None:
            bridge.signal("--pause")
        try:
            yield
        finally:
            if bridge is not None:
                bridge.signal("--resume")

    # -- entries copied in Clipman ------------------------------------------ #

    def _copied_clipman_entries(self) -> list[Any]:
        try:
            from quill.platform.windows.clipboard_history_windows import read_clipman_entries

            return list(read_clipman_entries() or [])
        except Exception:  # noqa: BLE001 - not Windows
            return []

    def _notice_clipman_entries(self) -> None:
        """Say once when entries copied in Clipman are on the clipboard."""
        entries = self._copied_clipman_entries()
        ids = tuple(entry.entry_id or entry.text[:20] for entry in entries)
        if not entries or ids == self._clipman_seen:
            self._clipman_seen = ids
            return
        self._clipman_seen = ids
        noun = "entry" if len(entries) == 1 else "entries"
        self._announce(  # type: ignore[attr-defined]
            f"{len(entries)} Clipman {noun} copied. Clipboard, Clipman, Use Copied "
            "Clipman Entries brings them into Inkwell."
        )

    def use_copied_clipman_entries(self) -> None:
        """Make the copied entries abbreviations, or add them to the history."""
        entries = self._copied_clipman_entries()
        service = self._clipboard_or_say("clipman_entries", clipman_entries=bool(entries))  # type: ignore[attr-defined]
        if service is None:
            return
        noun = "entry" if len(entries) == 1 else "entries"
        dialog = wx.MessageDialog(
            self.frame,
            f"{len(entries)} Clipman {noun} are on the clipboard. Make them abbreviations, "
            "or add them to Inkwell's clipboard history? Names and groups are kept.",
            "Clipman Entries",
            wx.YES_NO | wx.CANCEL | wx.ICON_QUESTION,
        )
        dialog.SetYesNoCancelLabels("Make &Abbreviations", "Add to &History", "Cancel")
        try:
            answer = self._show_modal_dialog(dialog, "Clipman Entries")  # type: ignore[attr-defined]
        finally:
            dialog.Destroy()
        if answer == wx.ID_YES:
            self._announce(self._clipman_entries_to_abbreviations(entries))  # type: ignore[attr-defined]
        elif answer == wx.ID_NO:
            self._announce(service.import_clipman(entries))  # type: ignore[attr-defined]

    def _clipman_entries_to_abbreviations(self, entries: list[Any]) -> str:
        """Named entries become Quick Insert abbreviations, through the Clipman importer."""
        from quill.core.abbreviations import save_abbreviation_library
        from quill.core.expansion.importers import clipman as clipman_import
        from quill.core.expansion.importers.plan import apply_plan, plan_import

        try:
            report = clipman_import.parse(
                clipman_document(entries), source_name="The copied Clipman entries"
            )
        except Exception as problem:  # noqa: BLE001 - a refusal is said, nothing changes
            return f"{problem} Nothing was changed."
        if not report.entries:
            return "None of those entries has a name, so none became an abbreviation."
        library = self._library  # type: ignore[attr-defined]
        plan = plan_import(report, library.abbreviations, suggested_group="From Clipman")
        applied = apply_plan(library.abbreviations, plan)
        library.abbreviations = applied.entries
        library.abbreviations.sort(key=lambda a: a.abbreviation.lower())
        save_abbreviation_library(library, self._data_dir)  # type: ignore[attr-defined]
        self._library_stamp = None
        self._reload_list()  # type: ignore[attr-defined]
        added = len(applied.record.added_ids)
        noun = "abbreviation" if added == 1 else "abbreviations"
        said = f"Made {added} {noun} for Quick Insert, in the category From Clipman."
        if plan.conflicts:
            said += f" {len(plan.conflicts)} kept your own entry with the same name."
        return said
